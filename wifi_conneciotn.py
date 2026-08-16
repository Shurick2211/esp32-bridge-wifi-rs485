import time
import network
import ntptime

def wifi_scan():
  """
  Scan for available Wi-Fi networks.
  
  :return: A list of dictionaries containing 'ssid' and 'signal' (in percent).
  """
  wlan = network.WLAN(network.STA_IF)
  wlan.active(True)
  try:
    raw_list = wlan.scan()
    networks = []
    for item in raw_list:
      ssid = item[0].decode('utf-8', 'ignore') if isinstance(item[0], bytes) else item[0]
      if not ssid:
        ssid = "<Hidden SSID>"
      
      rssi = item[3]
      
      # Convert RSSI (dBm) to percentage
      if rssi <= -100:
        percent = 0
      elif rssi >= -30:
        percent = 100
      else:
        percent = int((rssi + 100) * 100 / 70)
      
      networks.append({"ssid": ssid, "signal": percent})
    
    # Sort by signal strength (highest first)
    networks.sort(key=lambda x: x["signal"], reverse=True)
    return networks
  except Exception as e:
    print(f"Error during WiFi scan: {e}")
    return []

def available_wifi():
  scanned = wifi_scan()
  result = "\nAvailable Networks:"
  for net in scanned:
    result += f" - {net['ssid']}: {net['signal']}%"
  result += "\n"
  return result

def connect_wifi(wifi_ssid="HSnet", wifi_password="ytdktpfqe,mtn"):
  wlan = network.WLAN(network.STA_IF)
  wlan.active(True)
  time.sleep(1)

  print("Try to connect to Wi-Fi...")
  try:
    wlan.connect(wifi_ssid, wifi_password)
    for _ in range(10):
      time.sleep(1)
      if wlan.isconnected():
        break
    if wlan.isconnected():
      ssid = wlan.config('essid')
      print(f"Connected to: {ssid}")
      print(f"Connected! IP: {wlan.ifconfig()[0]}")
      
      try:
        ntptime.settime()
        print("Time synchronized successfully via NTP")
      except Exception as ntp_err:
        print(f"NTP time synchronization failed: {ntp_err}")
        
      return wlan
    else:
      print(f"Don't connect to Wi-Fi! Status: {wlan.status()}")
      wlan.disconnect()
      return None
  except Exception as e:
    print(f"Error connection: {e}")
    return None

def reconnect_wifi(wlan, wifi_ssid, wifi_password):
  wlan.disconnect()
  time.sleep(1)
  connect_wifi(wifi_ssid, wifi_password)
