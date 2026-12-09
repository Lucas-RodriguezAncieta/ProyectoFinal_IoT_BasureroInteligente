#pragma once
#include <Arduino.h>
#include <WiFiManager.h>

class BinNetworkManager {
 public:
  void begin();
  void update();
  bool ready() const;
 private:
  void startPortal(unsigned long now);
  void updateButton(unsigned long now);
  void startConnection(unsigned long now);
  WiFiManager portal_;
  unsigned long attemptStarted_=0, lastPortalEnd_=0, portalStarted_=0;
  unsigned long buttonChanged_=0, buttonPressed_=0;
  bool connecting_=false, portalActive_=false, portalCooldown_=false;
  bool connected_=false, clockStarted_=false, timeAnnounced_=false;
  bool buttonRaw_=false, buttonStable_=false, buttonArmed_=false, buttonHandled_=false;
};
