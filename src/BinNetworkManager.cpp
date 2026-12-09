#include "BinNetworkManager.h"
#include "CloudConfig.h"
#include <WiFi.h>
#include <time.h>
#include <string.h>

// Configure this macro only in the private CloudSecrets.h, not in the repository.
#ifndef BIN_PORTAL_PASSWORD
#define BIN_PORTAL_PASSWORD ""
#endif

namespace {
constexpr uint8_t BOOT_PIN=0;
constexpr unsigned long BUTTON_DEBOUNCE_MS=50, BUTTON_HOLD_MS=3000;
constexpr unsigned long CONNECT_TIMEOUT_MS=20000, PORTAL_TIMEOUT_MS=300000;
constexpr unsigned long PORTAL_RETRY_MS=60000;
constexpr char PORTAL_NAME[]="Basurero-Config";
}

void BinNetworkManager::begin() {
  pinMode(BOOT_PIN,INPUT_PULLUP);
  buttonRaw_=buttonStable_=digitalRead(BOOT_PIN)==LOW;
  buttonChanged_=millis();
  WiFi.persistent(true);
  WiFi.mode(WIFI_STA);
  WiFi.setAutoReconnect(false);
  portal_.setConfigPortalBlocking(false);
  portal_.setSaveConnectTimeout(5);
  portal_.setDebugOutput(false);
  if (portal_.getWiFiIsSaved()) {
    startConnection(millis());
  } else if (CloudSecrets::WIFI_SSID[0]) {
    // Bootstrap only when there is no saved network; subsequent attempts use NVS.
    attemptStarted_=millis(); connecting_=true;
    WiFi.begin(CloudSecrets::WIFI_SSID,CloudSecrets::WIFI_PASSWORD);
  } else {
    startPortal(millis());
  }
}

void BinNetworkManager::startConnection(unsigned long now) {
  attemptStarted_=now;
  connecting_=true;
  Serial.println("Intentando conectar WiFi guardado...");
  WiFi.begin();
}

void BinNetworkManager::startPortal(unsigned long now) {
  if (portalActive_) return;
  const size_t passwordLength=strlen(BIN_PORTAL_PASSWORD);
  if (passwordLength<8 || passwordLength>63) {
    Serial.println("Portal deshabilitado: configure BIN_PORTAL_PASSWORD en CloudSecrets.h (8 a 63 caracteres).");
    lastPortalEnd_=now; portalCooldown_=true;
    return;
  }
  // Do not clear NVS or saved WiFi credentials when opening the portal.
  connecting_=false;
  portal_.startConfigPortal(PORTAL_NAME,BIN_PORTAL_PASSWORD);
  portalActive_=portal_.getConfigPortalActive();
  if (portalActive_) {
    connected_=false; clockStarted_=false; timeAnnounced_=false;
    portalStarted_=now;
    Serial.println("Portal Basurero-Config activo.");
  } else {
    lastPortalEnd_=now; portalCooldown_=true;
    Serial.println("No se pudo iniciar el portal de configuracion.");
  }
}

void BinNetworkManager::updateButton(unsigned long now) {
  bool pressed=digitalRead(BOOT_PIN)==LOW;
  if (pressed!=buttonRaw_) { buttonRaw_=pressed; buttonChanged_=now; }
  if (buttonRaw_!=buttonStable_ && now-buttonChanged_>=BUTTON_DEBOUNCE_MS) {
    buttonStable_=buttonRaw_;
    if (!buttonStable_) { buttonArmed_=true; buttonHandled_=false; }
    else if (buttonArmed_) buttonPressed_=now;
  }
  // Require a released button after boot before accepting a long press.
  if (!buttonRaw_ && !buttonStable_ && now-buttonChanged_>=BUTTON_DEBOUNCE_MS) buttonArmed_=true;
  if (buttonArmed_ && buttonStable_ && !buttonHandled_ && now-buttonPressed_>=BUTTON_HOLD_MS) {
    buttonHandled_=true;
    startPortal(now);
  }
}

bool BinNetworkManager::ready() const {
  return !portalActive_ && WiFi.status()==WL_CONNECTED && time(nullptr)>1700000000;
}

void BinNetworkManager::update() {
  unsigned long now=millis();
  updateButton(now);
  if (portalActive_) {
    // The library closes its portal after a successful save and connection.
    portal_.process();
    now=millis();
    if (!portal_.getConfigPortalActive()) {
      portalActive_=false; portalCooldown_=true; lastPortalEnd_=now;
      connecting_=false;
      Serial.println("Portal cerrado; red configurada o portal detenido.");
    } else if (now-portalStarted_>=PORTAL_TIMEOUT_MS) {
      portal_.stopConfigPortal();
      portalActive_=false; portalCooldown_=true; lastPortalEnd_=now;
      connecting_=false;
      Serial.println("Portal cerrado por tiempo limite.");
    }
    return;
  }

  if (WiFi.status()!=WL_CONNECTED) {
    if (connected_) { Serial.println("WiFi desconectado."); connected_=false; clockStarted_=false; timeAnnounced_=false; }
    if (connecting_ && now-attemptStarted_>=CONNECT_TIMEOUT_MS) {
      connecting_=false;
      WiFi.disconnect();
      if (!portalCooldown_ || now-lastPortalEnd_>=PORTAL_RETRY_MS) startPortal(now);
      else attemptStarted_=now;
    } else if (!connecting_ && now-attemptStarted_>=CloudConfig::WIFI_RETRY_MS) {
      if (portal_.getWiFiIsSaved()) startConnection(now);
      else if (!portalCooldown_ || now-lastPortalEnd_>=PORTAL_RETRY_MS) startPortal(now);
    }
    return;
  }
  connecting_=false;
  if (!connected_) {
    connected_=true; portalCooldown_=false;
    Serial.print("WiFi conectado. IP: "); Serial.println(WiFi.localIP());
  }
  if (!clockStarted_) {
    configTime(0,0,"pool.ntp.org","time.nist.gov");
    clockStarted_=true;
    Serial.println("Esperando sincronizacion horaria NTP.");
  }
  if (!timeAnnounced_ && time(nullptr)>1700000000) {
    timeAnnounced_=true; Serial.println("Reloj sincronizado para TLS.");
  }
}
