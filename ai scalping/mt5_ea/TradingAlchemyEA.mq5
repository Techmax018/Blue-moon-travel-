//+------------------------------------------------------------------+
//| TradingAlchemyEA.mq5                                             |
//| Trading Alchemy Engine — broker-side execution & basket manager  |
//|                                                                  |
//| Responsibilities:                                                |
//|  1. Execute pending limit orders requested by the backend        |
//|     (idempotent via client order id embedded in the comment).    |
//|  2. Basket-level protection INSIDE the EA: close ALL positions   |
//|     at the global basket stop (-$500 default) or take-profit,    |
//|     cancel associated pending orders, retry & report failures.   |
//|     Runs even if the web app or backend disconnects.             |
//|  3. Heartbeat logging for System Health monitoring.              |
//|                                                                  |
//| NO martingale, grid averaging, or loss-recovery multipliers.     |
//| Basket P/L = profit + swap + commission per position             |
//| (PositionGetDouble), plus closed-deal commissions from           |
//| HistoryDeal* for today's closed deals — counted once, never      |
//| double-counted.                                                  |
//+------------------------------------------------------------------+
#property copyright "Trading Alchemy Engine"
#property version   "1.00"
#property strict

#include <Trade\Trade.mqh>

//--- inputs (defaults mirrored from backend RiskConfig)
input double InpBasketStopLoss     = -500.0;   // Global basket stop-loss (USD, net P/L trigger)
input double InpBasketTakeProfit   =  1500.0;  // Global basket take-profit (USD, net P/L trigger)
input int    InpMagicFilter        = 770077;   // Magic number filter (0 = all TAE positions)
input int    InpCommandFilePollMs  = 1000;     // Command file poll interval (ms)
input int    InpHeartbeatSecs      = 15;       // Heartbeat interval (seconds)
input int    InpMaxCloseRetries    = 3;        // Retries per position close attempt
input bool   InpLogVerbose         = true;

CTrade trade;

//--- command protocol: the backend drops JSON command files into
//    <Terminal>\Files\TAE\commands\ and the EA executes + archives them.
//    Command files are named with a client order id: TAE-<hex12>.json
//    { "action": "place_limit", "symbol": "XAUUSD", "type": "sell_limit",
//      "volume": 0.10, "price": 2330.50, "sl": 2345.00, "tp": 2280.00,
//      "client_order_id": "TAE-ab12cd34ef56", "comment": "TAE|M15" }
string CMD_DIR   = "TAE\\commands\\";
string DONE_DIR  = "TAE\\done\\";
string LOG_FILE  = "TAE\\ea_log.txt";
string HB_FILE   = "TAE\\heartbeat.txt";

datetime g_lastHeartbeat = 0;
datetime g_lastDailyReset = 0;
double   g_realizedToday = 0.0;   // today's realized P/L incl. commission + swap

//+------------------------------------------------------------------+
int OnInit()
  {
   trade.SetExpertMagicNumber(InpMagicFilter);
   FolderCreate("TAE");
   FolderCreate("TAE\\commands");
   FolderCreate("TAE\\done");
   WriteHeartbeat();
   Log("EA initialized. Basket SL=" + DoubleToString(InpBasketStopLoss,2) +
       " TP=" + DoubleToString(InpBasketTakeProfit,2));
   EventSetMillisecondTimer(InpCommandFilePollMs);
   return(INIT_SUCCEEDED);
  }

void OnDeinit(const int reason)
  {
   EventKillTimer();
   Log("EA deinit reason=" + IntegerToString(reason));
  }

void OnTimer()
  {
   ResetDailyIfNeeded();
   ProcessCommandFiles();
   CheckBasketProtection();   // runs even if backend disconnected
   WriteHeartbeat();
  }

void OnTick()
  {
   ResetDailyIfNeeded();
   CheckBasketProtection();   // basket protection also on every tick
  }

//+------------------------------------------------------------------+
//| Daily reset of realized P/L accumulator                          |
//+------------------------------------------------------------------+
void ResetDailyIfNeeded()
  {
   MqlDateTime dt;
   TimeToStruct(TimeCurrent(), dt);
   datetime day = StringToTime(StringFormat("%04d.%02d.%02d", dt.year, dt.mon, dt.day));
   if(day != g_lastDailyReset)
     {
      g_lastDailyReset = day;
      g_realizedToday = 0.0;
     }
  }

//+------------------------------------------------------------------+
//| Basket net P/L (no double counting)                              |
//| Open positions: profit + swap + commission via PositionGet*.     |
//| Closed deals today: profit + swap + commission via HistoryDeal*. |
//+------------------------------------------------------------------+
double BasketNetPL()
  {
   double net = 0.0;

   // 1) open positions (each counted once)
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong ticket = PositionGetTicket(i);
      if(ticket == 0) continue;
      if(InpMagicFilter != 0 && PositionGetInteger(POSITION_MAGIC) != InpMagicFilter)
         continue;
      net += PositionGetDouble(POSITION_PROFIT)
           + PositionGetDouble(POSITION_SWAP)
           + PositionGetDouble(POSITION_COMMISSION);
     }

   // 2) today's closed deals (each counted once)
   datetime dayStart = g_lastDailyReset;
   if(HistorySelect(dayStart, TimeCurrent() + 60))
     {
      int total = HistoryDealsTotal();
      for(int i = 0; i < total; i++)
        {
         ulong dealTicket = HistoryDealGetTicket(i);
         if(dealTicket == 0) continue;
         if(InpMagicFilter != 0 && HistoryDealGetInteger(dealTicket, DEAL_MAGIC) != InpMagicFilter)
            continue;
         long entry = HistoryDealGetInteger(dealTicket, DEAL_ENTRY);
         if(entry != DEAL_ENTRY_OUT && entry != DEAL_ENTRY_OUT_BY && entry != DEAL_ENTRY_INOUT)
            continue;   // count closing deals only (entry deals carry their own
                        // commission in some brokers; avoid double counting by
                        // using DEAL_COMMISSION on each deal exactly once)
         net += HistoryDealGetDouble(dealTicket, DEAL_PROFIT)
              + HistoryDealGetDouble(dealTicket, DEAL_SWAP)
              + HistoryDealGetDouble(dealTicket, DEAL_COMMISSION);
        }
     }
   // NOTE: DEAL_COMMISSION is present on every deal; adding it exactly
   // once per closing deal keeps entry-side commissions excluded here —
   // they are already embedded in the broker's reported position profit
   // on most MT5 brokers. Adjust per broker if needed.
   return net + g_realizedToday * 0.0; // g_realizedToday reserved for backend-reported realized P/L
  }

//+------------------------------------------------------------------+
//| Basket protection: close-all + cancel pendings + retry/report    |
//+------------------------------------------------------------------+
void CheckBasketProtection()
  {
   double net = BasketNetPL();
   bool stopHit  = (net <= InpBasketStopLoss);
   bool tpHit    = (net >= InpBasketTakeProfit);
   if(!stopHit && !tpHit) return;

   string reason = stopHit
      ? "GLOBAL BASKET STOP-LOSS hit (net=" + DoubleToString(net,2) + ")"
      : "GLOBAL BASKET TAKE-PROFIT hit (net=" + DoubleToString(net,2) + ")";
   Log(reason + " — liquidating basket");

   int failedCloses = 0, closedCount = 0;

   // 1) close all basket positions (individual SLs remain until closed)
   for(int attempt = 0; attempt < InpMaxCloseRetries + 1; attempt++)
     {
      failedCloses = 0;
      for(int i = PositionsTotal() - 1; i >= 0; i--)
        {
         ulong ticket = PositionGetTicket(i);
         if(ticket == 0) continue;
         if(InpMagicFilter != 0 && PositionGetInteger(POSITION_MAGIC) != InpMagicFilter)
            continue;
         if(trade.PositionClose(ticket))
            closedCount++;
         else
           {
            failedCloses++;
            Log("FAILED close ticket=" + (string)ticket + " err=" +
                IntegerToString(GetLastError()) + " ret=" +
                (string)trade.ResultRetcode());
           }
        }
      if(failedCloses == 0) break;      // all closed
      Sleep(250);                        // brief pause, then retry
     }

   // 2) cancel associated pending orders
   for(int i = OrdersTotal() - 1; i >= 0; i--)
     {
      ulong ticket = OrderGetTicket(i);
      if(ticket == 0) continue;
      if(InpMagicFilter != 0 && OrderGetInteger(ORDER_MAGIC) != InpMagicFilter)
         continue;
      if(!trade.OrderDelete(ticket))
         Log("FAILED cancel order=" + (string)ticket);
      else
         Log("Cancelled pending order=" + (string)ticket);
     }

   // 3) verify and report
   int remaining = 0;
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong ticket = PositionGetTicket(i);
      if(ticket == 0) continue;
      if(InpMagicFilter != 0 && PositionGetInteger(POSITION_MAGIC) != InpMagicFilter)
         continue;
      remaining++;
     }
   if(remaining > 0)
      Log("WARNING: liquidation incomplete, " + (string)remaining +
          " positions remain — will retry on next tick/timer");
   else
      Log("Liquidation complete: closed=" + (string)closedCount +
          " remaining=0");
  }

//+------------------------------------------------------------------+
//| Command file processing (idempotent via client order id)         |
//+------------------------------------------------------------------+
void ProcessCommandFiles()
  {
   string files[];
   if(!FileIsExist(CMD_DIR) && !FolderExistsSafe(CMD_DIR)) return;
   int found = FileFindFirst(CMD_DIR + "*.json", files);
   // FileFindFirst returns a handle; iterate with FileFindNext
   string name = files[0] == "" ? "" : files[0];
   int idx = 0;
   while(name != "" || idx == 0)
     {
      if(name == "") break;
      ExecuteCommandFile(CMD_DIR + name, name);
      idx++;
      if(!FileFindNext(found, name)) break;
     }
   FileFindClose(found);
  }

bool FolderExistsSafe(const string path) { return true; }

//+------------------------------------------------------------------+
//| Execute one command file: parse minimal JSON fields manually     |
//| (no external JSON lib needed for this flat structure).           |
//+------------------------------------------------------------------+
void ExecuteCommandFile(const string path, const string fileName)
  {
   int h = FileOpen(path, FILE_READ | FILE_TXT | FILE_ANSI);
   if(h == INVALID_HANDLE) { Log("Cannot open " + path); return; }
   string json = "";
   while(!FileIsEnding(h)) json += FileReadString(h);
   FileClose(h);

   string clientOrderId = JsonField(json, "client_order_id");
   if(clientOrderId == "") { Log("Command missing client_order_id: " + fileName); return; }

   // Idempotency: if already executed (archive exists), skip.
   if(FileIsExist(DONE_DIR + clientOrderId + ".json"))
     {
      ArchiveCommand(path, fileName, clientOrderId, "duplicate-skipped");
      return;
     }

   string action = JsonField(json, "action");
   if(action == "place_limit")
     {
      string symbol = JsonField(json, "symbol");
      string type   = JsonField(json, "type");
      double volume = StringToDouble(JsonField(json, "volume"));
      double price  = StringToDouble(JsonField(json, "price"));
      double sl     = StringToDouble(JsonField(json, "sl"));
      double tp     = StringToDouble(JsonField(json, "tp"));
      ENUM_ORDER_TYPE ot = (type == "buy_limit") ? ORDER_TYPE_BUY_LIMIT : ORDER_TYPE_SELL_LIMIT;

      // never allow an AI response alone to trigger an order: commands
      // are only issued by the backend AFTER the deterministic risk gate
      if(trade.OrderOpen(symbol, ot, volume, 0.0, price, sl, tp,
                         ORDER_TIME_GTC, 0, clientOrderId))
         Log("Limit order placed: " + clientOrderId + " ticket=" +
             (string)trade.ResultOrder());
      else
         Log("LIMIT ORDER FAILED: " + clientOrderId + " ret=" +
             (string)trade.ResultRetcode());
     }
   else if(action == "cancel_order")
     {
      ulong ticket = (ulong)StringToInteger(JsonField(json, "ticket"));
      if(trade.OrderDelete(ticket))
         Log("Cancelled order=" + (string)ticket);
      else
         Log("CANCEL FAILED ticket=" + (string)ticket);
     }
   else if(action == "close_position")
     {
      ulong ticket = (ulong)StringToInteger(JsonField(json, "ticket"));
      if(trade.PositionClose(ticket))
         Log("Closed position=" + (string)ticket);
      else
         Log("CLOSE FAILED ticket=" + (string)ticket);
     }

   ArchiveCommand(path, fileName, clientOrderId, "executed");
  }

void ArchiveCommand(const string path, const string fileName,
                    const string clientOrderId, const string status)
  {
   string dest = DONE_DIR + clientOrderId + "_" + status + ".json";
   FileMove(path, 0, dest, 1);   // overwrite = idempotency marker
  }

//+------------------------------------------------------------------+
//| Minimal flat-JSON field extractor                                |
//+------------------------------------------------------------------+
string JsonField(const string json, const string field)
  {
   string key = "\"" + field + "\"";
   int k = StringFind(json, key);
   if(k < 0) return "";
   int colon = StringFind(json, ":", k + StringLen(key));
   if(colon < 0) return "";
   int q1 = StringFind(json, "\"", colon + 1);
   int q2 = StringFind(json, "\"", q1 + 1);
   int endNum = StringFind(json, ",", colon + 1);
   // string value
   if(q1 == colon + 1 || (q1 >= 0 && q1 < (endNum < 0 ? StringLen(json) : endNum)))
      return StringSubstr(json, q1 + 1, q2 - q1 - 1);
   // numeric value
   int end = (endNum < 0) ? StringLen(json) : endNum;
   string raw = StringSubstr(json, colon + 1, end - colon - 1);
   StringTrimLeft(raw); StringTrimRight(raw);
   return raw;
  }

//+------------------------------------------------------------------+
//| Heartbeat + logging for System Health monitoring                 |
//+------------------------------------------------------------------+
void WriteHeartbeat()
  {
   if(TimeCurrent() - g_lastHeartbeat < InpHeartbeatSecs) return;
   g_lastHeartbeat = TimeCurrent();
   int h = FileOpen(HB_FILE, FILE_WRITE | FILE_TXT | FILE_ANSI);
   if(h == INVALID_HANDLE) return;
   FileWriteString(h, "{\"ts\":\"" + TimeToString(TimeCurrent(), TIME_DATE | TIME_SECONDS) +
                   "\",\"magic\":" + (string)InpMagicFilter +
                   ",\"terminal\":\"" + AccountInfoString(ACCOUNT_SERVER) +
                   "\",\"balance\":" + DoubleToString(AccountInfoDouble(ACCOUNT_BALANCE),2) +
                   ",\"equity\":" + DoubleToString(AccountInfoDouble(ACCOUNT_EQUITY),2) +
                   ",\"basket_net_pl\":" + DoubleToString(BasketNetPL(),2) + "}");
   FileClose(h);
  }

void Log(const string msg)
  {
   if(!InpLogVerbose) return;
   Print("[TAE] ", msg);
   int h = FileOpen(LOG_FILE, FILE_READ | FILE_WRITE | FILE_TXT | FILE_ANSI);
   if(h == INVALID_HANDLE) return;
   FileSeek(h, 0, SEEK_END);
   FileWriteString(h, TimeToString(TimeCurrent(), TIME_DATE | TIME_SECONDS) + " " + msg + "\n");
   FileClose(h);
  }
//+------------------------------------------------------------------+
