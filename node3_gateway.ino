#include <LoRa.h>
#include "config.h"
#include "modules.h"

static uint32_t lastHello = 0;
static String serialLine;

static void emitEvent(const String &type, const String &payload) {
  Serial.print(type); Serial.print('|'); Serial.println(payload);
}

static void handleSerialLine(String line) {
  line.trim();
  if (!line.length()) return;
  if (line == "STATUS") {
    emitEvent("STATUS", Routing::statusJson());
    return;
  }
  if (line == "PING") {
    emitEvent("PONG", "NODE3");
    return;
  }
  if (line.startsWith("SEND|")) {
    int split = line.indexOf('|', 5);
    if (split < 0) { emitEvent("ERROR", "Use SEND|destination|message"); return; }
    int destination = line.substring(5, split).toInt();
    String message = line.substring(split + 1);
    String packet;
    if (!Routing::sendFromDashboard(destination, message, packet)) {
      emitEvent("ERROR", "Invalid or oversized message"); return;
    }
    bool ok = Radio::send(packet);
    emitEvent(ok ? "TX" : "ERROR", packet);
    return;
  }
  emitEvent("ERROR", "Unknown command");
}

void setup() {
  Serial.begin(SERIAL_BAUD);
  delay(500);
  emitEvent("BOOT", "NODE3_STARTING");
  Routing::begin();
  if (!Radio::begin()) {
    emitEvent("ERROR", "SX1278_INIT_FAILED_CHECK_WIRING");
    while (true) delay(1000);
  }
  LoRa.receive();
  emitEvent("READY", "NODE3_RADIO_READY_433MHZ");
}

void loop() {
  while (Serial.available()) {
    char c = (char)Serial.read();
    if (c == '\n') { handleSerialLine(serialLine); serialLine = ""; }
    else if (c != '\r' && serialLine.length() < 300) serialLine += c;
  }

  String packet; int rssi = 0; float snr = 0;
  if (Radio::receive(packet, rssi, snr)) {
    int sender = -1, destination = -1;
    String message;
    String forwardPacket; int nextHop = -1;
    bool shouldForward = Routing::onReceive(packet, rssi, snr, forwardPacket, nextHop);
    emitEvent("RX", packet + "|RSSI=" + String(rssi) + "|SNR=" + String(snr, 1));
    if (shouldForward) {
      bool ok = Radio::send(forwardPacket);
      emitEvent(ok ? "FORWARD" : "ERROR", "next=" + String(nextHop) + ",packet=" + forwardPacket);
    }
  }

  if (millis() - lastHello >= HELLO_INTERVAL_MS) {
    lastHello = millis();
    // Node 3 announces itself using the same three-field text packet shape.
    Radio::send(String(NODE_ID) + "|0|@G4HELLO");
  }
  static uint32_t lastPrune = 0;
  if (millis() - lastPrune > 5000) { Routing::prune(); lastPrune = millis(); }
}
