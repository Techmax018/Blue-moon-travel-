//+------------------------------------------------------------------+
//|                                                  BasketGuard.mq5 |
//|  Basket-level protection for Trading Alchemy. Runs inside MT5,   |
//|  so it keeps enforcing limits if the backend or web app is down. |
//|                                                                  |
//|  COMPILED AND TESTED ON MT5 BUILD: NOT VERIFIED IN THIS SANDBOX.  |
//|  Validate on a DEMO account before any live use.                 |
//+------------------------------------------------------------------+
#property copyright "Trading Alchemy"
#property version   "0.1"
#property strict

#include <Trade/Trade.mqh>

//--- inputs
input long   InpMagic          = 260001;  // Magic number of the basket this EA guards
input double InpBasketStopUSD  = -500.0;  // Global loss threshold in account currency (must be < 0)
input double InpBasketTakeUSD  = 0.0;     // Global profit target (0 = disabled)
input int    InpTimerMs        = 1000;    // Check interval in milliseconds
input int    InpCloseAttempts  = 3;       // Close/cancel retries per liquidation pass
input int    InpAttemptPauseMs = 200;     // Pause between retries

//--- global variables (readable by the backend to block new entries)
const string GV_BLOCK     = "TA_ENTRY_BLOCK";      // 1 = no new entries
const string GV_HEARTBEAT = "TA_EA_HEARTBEAT";     // last heartbeat (unix seconds)
const string GV_START     = "TA_BASKET_START";     // basket start (unix seconds)
const string GV_ALERT     = "TA_LIQUIDATION_FAIL"; // 1 = liquidation failed, needs operator

CTrade   trade;
datetime basketStart  = 0;
bool     liquidating  = false;
string   pendingReason = "";

//+------------------------------------------------------------------+
int OnInit()
{
   if(InpBasketStopUSD >= 0.0)
   {
      Print("BasketGuard: InpBasketStopUSD must be negative. Refusing to start.");
      return INIT_PARAMETERS_INCORRECT;
   }
   if(InpBasketTakeUSD < 0.0)
   {
      Print("BasketGuard: InpBasketTakeUSD cannot be negative.");
      return INIT_PARAMETERS_INCORRECT;
   }

   trade.SetExpertMagicNumber(InpMagic);
   trade.SetAsyncMode(false);

   // Initialize observable state so local bridge clients can distinguish a
   // clear entry gate from a missing/unavailable Global Variable.
   if(!GlobalVariableCheck(GV_BLOCK))
      GlobalVariableSet(GV_BLOCK, 0.0);
   if(!GlobalVariableCheck(GV_ALERT))
      GlobalVariableSet(GV_ALERT, 0.0);

   if(GlobalVariableCheck(GV_START))
      basketStart = (datetime)(long)GlobalVariableGet(GV_START);
   else
   {
      basketStart = TimeCurrent();
      GlobalVariableSet(GV_START, (double)(long)basketStart);
   }

   // If the EA restarted mid-liquidation, resume it.
   if(GlobalVariableCheck(GV_BLOCK) && GlobalVariableGet(GV_BLOCK) == 1.0)
   {
      liquidating = true;
      pendingReason = "RESUME_AFTER_RESTART";
   }

   EventSetMillisecondTimer(InpTimerMs);
   Print("BasketGuard started. Magic=", InpMagic, " StopUSD=", InpBasketStopUSD,
         " TakeUSD=", InpBasketTakeUSD, " basketStart=", TimeToString(basketStart));
   return INIT_SUCCEEDED;
}

//+------------------------------------------------------------------+
void OnDeinit(const int reason)
{
   EventKillTimer();
}

//+------------------------------------------------------------------+
void OnTimer()
{
   GlobalVariableSet(GV_HEARTBEAT, (double)(long)TimeCurrent());

   // Keep working an unfinished liquidation until the basket is verified flat.
   if(liquidating)
   {
      Liquidate(pendingReason, 0.0);
      return;
   }

   double net = BasketNetPnL();

   if(net <= InpBasketStopUSD)
   {
      Liquidate("GLOBAL_LOSS", net);
      return;
   }
   if(InpBasketTakeUSD > 0.0 && net >= InpBasketTakeUSD)
   {
      Liquidate("GLOBAL_TP", net);
      return;
   }
}

//+------------------------------------------------------------------+
// Net basket P/L with NO double counting:
//  - open positions contribute floating profit + accrued swap
//  - closed deals contribute profit + commission + swap + fee, read from history
// Commission is booked on the entry deal, so it is never added to open positions.
//+------------------------------------------------------------------+
double BasketNetPnL()
{
   double openPnl = 0.0;
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong ticket = PositionGetTicket(i);
      if(ticket == 0) continue;
      if(PositionGetInteger(POSITION_MAGIC) != InpMagic) continue;
      openPnl += PositionGetDouble(POSITION_PROFIT) + PositionGetDouble(POSITION_SWAP);
   }

   double realized = 0.0;
   if(HistorySelect(basketStart, TimeCurrent() + 1))
   {
      int total = HistoryDealsTotal();
      for(int i = 0; i < total; i++)
      {
         ulong deal = HistoryDealGetTicket(i);
         if(deal == 0) continue;
         if(HistoryDealGetInteger(deal, DEAL_MAGIC) != InpMagic) continue;
         realized += HistoryDealGetDouble(deal, DEAL_PROFIT)
                   + HistoryDealGetDouble(deal, DEAL_COMMISSION)
                   + HistoryDealGetDouble(deal, DEAL_SWAP)
                   + HistoryDealGetDouble(deal, DEAL_FEE);
      }
   }
   return openPnl + realized;
}

//+------------------------------------------------------------------+
int BasketPositionCount()
{
   int n = 0;
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong ticket = PositionGetTicket(i);
      if(ticket == 0) continue;
      if(PositionGetInteger(POSITION_MAGIC) == InpMagic) n++;
   }
   return n;
}

//+------------------------------------------------------------------+
int BasketOrderCount()
{
   int n = 0;
   for(int i = OrdersTotal() - 1; i >= 0; i--)
   {
      ulong ticket = OrderGetTicket(i);
      if(ticket == 0) continue;
      if(OrderGetInteger(ORDER_MAGIC) == InpMagic) n++;
   }
   return n;
}

//+------------------------------------------------------------------+
// Liquidate the basket: block entries, cancel pending orders first (so nothing fills
// mid-close), close all positions, retry, then verify flat. If not flat, raise an alert
// flag and keep retrying on each timer tick.
//+------------------------------------------------------------------+
void Liquidate(string reason, double net)
{
   if(!liquidating)
   {
      liquidating = true;
      pendingReason = reason;
      GlobalVariableSet(GV_BLOCK, 1.0);
      Print("BasketGuard LIQUIDATION (", reason, ") net=", DoubleToString(net, 2));
   }

   for(int attempt = 1; attempt <= InpCloseAttempts; attempt++)
   {
      // 1) cancel pending orders
      for(int i = OrdersTotal() - 1; i >= 0; i--)
      {
         ulong ot = OrderGetTicket(i);
         if(ot == 0) continue;
         if(OrderGetInteger(ORDER_MAGIC) != InpMagic) continue;
         if(!trade.OrderDelete(ot))
            Print("BasketGuard: failed to cancel order ", ot, " rc=", trade.ResultRetcode(),
                  " ", trade.ResultRetcodeDescription());
      }

      // 2) close positions
      for(int i = PositionsTotal() - 1; i >= 0; i--)
      {
         ulong pt = PositionGetTicket(i);
         if(pt == 0) continue;
         if(PositionGetInteger(POSITION_MAGIC) != InpMagic) continue;
         if(!trade.PositionClose(pt))
            Print("BasketGuard: failed to close position ", pt, " rc=", trade.ResultRetcode(),
                  " ", trade.ResultRetcodeDescription());
      }

      // 3) verify
      if(BasketPositionCount() == 0 && BasketOrderCount() == 0)
      {
         FinishLiquidation();
         return;
      }
      Sleep(InpAttemptPauseMs);
   }

   GlobalVariableSet(GV_ALERT, 1.0);
   Print("BasketGuard: basket NOT flat after ", InpCloseAttempts,
         " attempts. Entries stay blocked. Operator action required.");
}

//+------------------------------------------------------------------+
void FinishLiquidation()
{
   liquidating = false;
   // Start a new basket one second later so the old basket's closing deals are excluded.
   basketStart = TimeCurrent() + 1;
   GlobalVariableSet(GV_START, (double)(long)basketStart);
   GlobalVariableSet(GV_ALERT, 0.0);
   GlobalVariableSet(GV_BLOCK, 0.0);
   Print("BasketGuard: basket verified flat. New basket starts at ", TimeToString(basketStart));
}
//+------------------------------------------------------------------+
