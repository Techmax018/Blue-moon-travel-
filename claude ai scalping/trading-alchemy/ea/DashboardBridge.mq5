//+------------------------------------------------------------------+
//|                                             DashboardBridge.mq5  |
//| Read-only local MT5 telemetry publisher for the Trading Alchemy  |
//| FastAPI dashboard. Does not submit, modify, or close orders.     |
//+------------------------------------------------------------------+
#property copyright "Trading Alchemy"
#property version   "1.0"
#property strict

input string InpBridgeUrl             = "http://127.0.0.1:8001/bridge/mt5/snapshot";
input string InpBridgeTokenFile      = "TA_MT5_BRIDGE_TOKEN.txt";
input long   InpMagic                = 260001;
input int    InpPublishIntervalSec   = 2;
input int    InpRequestTimeoutMs     = 1500;
input int    InpLogIntervalSec       = 60;

const string GV_BLOCK     = "TA_ENTRY_BLOCK";
const string GV_HEARTBEAT = "TA_EA_HEARTBEAT";

string bridgeToken = "";
datetime lastPublish = 0;
datetime lastErrorLog = 0;
string lastError = "";
int nextTrancheIndex = 1;

//+------------------------------------------------------------------+
int OnInit()
{
   if(InpPublishIntervalSec < 1 || InpRequestTimeoutMs < 100)
   {
      Print("DashboardBridge: invalid publish interval or request timeout.");
      return INIT_PARAMETERS_INCORRECT;
   }
   if(StringFind(InpBridgeUrl, "http://127.0.0.1:") != 0 &&
      StringFind(InpBridgeUrl, "http://localhost:") != 0)
   {
      Print("DashboardBridge: refusing non-loopback URL. Use localhost only.");
      return INIT_PARAMETERS_INCORRECT;
   }

   int file = FileOpen(InpBridgeTokenFile, FILE_READ | FILE_TXT | FILE_ANSI | FILE_COMMON);
   if(file == INVALID_HANDLE)
   {
      Print("DashboardBridge: token file not found in MT5 Common\\Files: ",
            InpBridgeTokenFile, " error=", GetLastError());
      return INIT_FAILED;
   }
   bridgeToken = FileReadString(file);
   FileClose(file);
   StringTrimLeft(bridgeToken);
   StringTrimRight(bridgeToken);
   if(StringLen(bridgeToken) < 32)
   {
      Print("DashboardBridge: bridge token must contain at least 32 characters.");
      bridgeToken = "";
      return INIT_PARAMETERS_INCORRECT;
   }

   EventSetTimer(1);
   Print("DashboardBridge started in read-only mode. Allow this URL in MT5 WebRequest settings: ",
         "http://127.0.0.1:8001");
   return INIT_SUCCEEDED;
}

//+------------------------------------------------------------------+
void OnDeinit(const int reason)
{
   EventKillTimer();
   bridgeToken = "";
}

//+------------------------------------------------------------------+
void OnTimer()
{
   datetime now = TimeLocal();
   if(lastPublish != 0 && now - lastPublish < InpPublishIntervalSec)
      return;
   lastPublish = now;
   PublishSnapshot();
}

//+------------------------------------------------------------------+
string JsonEscape(string value)
{
   StringReplace(value, "\\", "\\\\");
   StringReplace(value, "\"", "\\\"");
   StringReplace(value, "\r", "\\r");
   StringReplace(value, "\n", "\\n");
   return value;
}

//+------------------------------------------------------------------+
string NumberOrNull(double value, bool valid)
{
   if(!valid || !MathIsValidNumber(value))
      return "null";
   return DoubleToString(value, 8);
}

//+------------------------------------------------------------------+
string PlanFromComment(string comment)
{
   if(StringFind(comment, "TA1:") == 0)
      return "PLAN_1_FIB_FVG";
   if(StringFind(comment, "TA2:") == 0)
      return "PLAN_2_SMC_RETEST";
   return "UNKNOWN";
}

//+------------------------------------------------------------------+
void AppendTranche(string &items, int index, string plan, string symbol,
                   string action, double volume, double entry, double pnl,
                   bool hasPnl, string status)
{
   if(index > 5)
      return;
   if(StringLen(items) > 0)
      items += ",";

   string format = "{\"tranche_index\":%d,\"strategy_plan\":\"%s\",\"symbol\":\"%s\"," +
      "\"action\":\"%s\",\"volume\":%s,\"entry_price\":%s,\"pnl_usd\":%s," +
      "\"status\":\"%s\"}";
   items += StringFormat(format,
      index, JsonEscape(plan), JsonEscape(symbol), action,
      NumberOrNull(volume, true), NumberOrNull(entry, entry > 0.0),
      NumberOrNull(pnl, hasPnl), status);
}

//+------------------------------------------------------------------+
bool IsBuyOrderType(ENUM_ORDER_TYPE type)
{
   return type == ORDER_TYPE_BUY_LIMIT || type == ORDER_TYPE_BUY_STOP ||
          type == ORDER_TYPE_BUY_STOP_LIMIT;
}

//+------------------------------------------------------------------+
string BuildSnapshot()
{
   double floatingPnl = 0.0;
   string tranches = "";
   nextTrancheIndex = 1;

   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong ticket = PositionGetTicket(i);
      if(ticket == 0 || PositionGetInteger(POSITION_MAGIC) != InpMagic)
         continue;

      floatingPnl += PositionGetDouble(POSITION_PROFIT) +
                     PositionGetDouble(POSITION_SWAP);
      if(nextTrancheIndex <= 5)
      {
         ENUM_POSITION_TYPE type =
            (ENUM_POSITION_TYPE)PositionGetInteger(POSITION_TYPE);
         AppendTranche(tranches, nextTrancheIndex,
                       PlanFromComment(PositionGetString(POSITION_COMMENT)),
                       PositionGetString(POSITION_SYMBOL),
                       type == POSITION_TYPE_BUY ? "BUY" : "SELL",
                       PositionGetDouble(POSITION_VOLUME),
                       PositionGetDouble(POSITION_PRICE_OPEN),
                       PositionGetDouble(POSITION_PROFIT) + PositionGetDouble(POSITION_SWAP),
                       true, "FILLED");
         nextTrancheIndex++;
      }
   }

   for(int i = OrdersTotal() - 1; i >= 0; i--)
   {
      ulong ticket = OrderGetTicket(i);
      if(ticket == 0 || OrderGetInteger(ORDER_MAGIC) != InpMagic)
         continue;

      ENUM_ORDER_TYPE type = (ENUM_ORDER_TYPE)OrderGetInteger(ORDER_TYPE);
      if(nextTrancheIndex <= 5)
      {
         AppendTranche(tranches, nextTrancheIndex,
                       PlanFromComment(OrderGetString(ORDER_COMMENT)),
                       OrderGetString(ORDER_SYMBOL),
                       IsBuyOrderType(type) ? "BUY" : "SELL",
                       OrderGetDouble(ORDER_VOLUME_CURRENT),
                       OrderGetDouble(ORDER_PRICE_OPEN), 0.0, false, "PENDING");
         nextTrancheIndex++;
      }
   }

   bool hasBlock = GlobalVariableCheck(GV_BLOCK);
   string entryBlockJson = hasBlock
      ? (GlobalVariableGet(GV_BLOCK) == 1.0 ? "true" : "false")
      : "null";

   bool hasHeartbeat = GlobalVariableCheck(GV_HEARTBEAT);
   string heartbeatJson = "null";
   if(hasHeartbeat)
   {
      double age = (double)TimeCurrent() - GlobalVariableGet(GV_HEARTBEAT);
      if(age < 0.0)
         age = 0.0;
      heartbeatJson = NumberOrNull(age, true);
   }

   string status = hasBlock
      ? "BasketGuard state connected"
      : "BasketGuard Global Variables unavailable";
   double equity = AccountInfoDouble(ACCOUNT_EQUITY);
   double margin = AccountInfoDouble(ACCOUNT_MARGIN);

   string format = "{\"available\":true,\"source_status\":\"%s\"," +
      "\"floating_pnl_usd\":%s,\"entry_block\":%s," +
      "\"ea_heartbeat_age_seconds\":%s,\"equity_usd\":%s,\"margin_usd\":%s," +
      "\"plan_1\":{\"status\":\"UNAVAILABLE\"}," +
      "\"plan_2\":{\"status\":\"UNAVAILABLE\"},\"tranches\":[%s]}";
   return StringFormat(format,
      status, NumberOrNull(floatingPnl, true), entryBlockJson, heartbeatJson,
      NumberOrNull(equity, true), NumberOrNull(margin, true), tranches);
}

//+------------------------------------------------------------------+
void LogBridgeError(string message)
{
   datetime now = TimeLocal();
   if(message == lastError && lastErrorLog != 0 &&
      now - lastErrorLog < InpLogIntervalSec)
      return;
   lastError = message;
   lastErrorLog = now;
   Print("DashboardBridge: ", message);
}

//+------------------------------------------------------------------+
void PublishSnapshot()
{
   string body = BuildSnapshot();
   char request[];
   int copied = StringToCharArray(body, request, 0, WHOLE_ARRAY, CP_UTF8);
   if(copied <= 1)
   {
      LogBridgeError("failed to encode dashboard snapshot.");
      return;
   }
   ArrayResize(request, copied - 1);

   char response[];
   string responseHeaders;
   string headers = "Content-Type: application/json\r\n" +
                    "X-TA-Bridge-Token: " + bridgeToken + "\r\n";
   ResetLastError();
   int httpStatus = WebRequest("POST", InpBridgeUrl, headers,
                           InpRequestTimeoutMs, request, response,
                           responseHeaders);
   if(httpStatus < 200 || httpStatus >= 300)
   {
      int error = GetLastError();
      LogBridgeError(StringFormat("POST failed; HTTP status=%d terminal error=%d. Check backend, token file, and allowed WebRequest URL.",
                                  httpStatus, error));
      return;
   }
   lastError = "";
}
//+------------------------------------------------------------------+
