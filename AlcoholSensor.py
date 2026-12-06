from machine import Pin, ADC
import time

CLK = Pin(22, Pin.OUT)
DIO = Pin(21, Pin.OUT)

adc = ADC(Pin(34))
adc.atten(ADC.ATTN_11DB)
adc.width(ADC.WIDTH_12BIT)

buzzer = Pin(15, Pin.OUT)
buzzer.value(0)

WARMUP_SAMPLES = 80
MEASURE_SAMPLES = 8
NOISE_DEADZONE = 20
MAX_DELTA = 1200
EMA_ALPHA = 0.2
PROMILLE_MAX = 2.00
ALARM_PROMILLE = 0.30

DIGIT_CODES = [
  0x3F, 0x06, 0x5B, 0x4F, 0x66,
  0x6D, 0x7D, 0x07, 0x7F, 0x6F
]

def start():
  DIO.init(Pin.OUT)
  CLK.value(1)
  DIO.value(1)
  time.sleep_us(2)
  DIO.value(0)
  time.sleep_us(2)
  CLK.value(0)

def stop():
  DIO.init(Pin.OUT)
  CLK.value(0)
  DIO.value(0)
  time.sleep_us(2)
  CLK.value(1)
  time.sleep_us(2)
  DIO.value(1)

def ack():
  DIO.init(Pin.IN)
  CLK.value(1)
  time.sleep_us(2)
  CLK.value(0)
  DIO.init(Pin.OUT)

def writeByte(data):
  DIO.init(Pin.OUT)
  for i in range(8):
    CLK.value(0)
    if data & 0x80:
      DIO.value(1)
    else:
      DIO.value(0)
    data <<= 1
    time.sleep_us(2)
    CLK.value(1)
    time.sleep_us(2)
  CLK.value(0)
  ack()

def setBrightness(level):
  start()
  writeByte(0x48)
  writeByte((level << 4) | 0x01)
  stop()

def displayOnOFF(state):
  start()
  writeByte(0x48)
  writeByte(0x01 if state else 0x00)
  stop()

def displayBit(bit, num, dot=0):
  addr = [0x68, 0x6A, 0x6C, 0x6E]
  code = DIGIT_CODES[num] | (0x80 if dot else 0x00)
  start()
  writeByte(addr[bit - 1])
  writeByte(code)
  stop()

def displayDot(bit, state):
  pass

def InitDigitalTube():
  setBrightness(3)
  displayOnOFF(1)
  for bit in range(1, 5):
    start()
    writeByte([0x68, 0x6A, 0x6C, 0x6E][bit - 1])
    writeByte(0x00)
    stop()

def ShowNum(num):
  d1 = num % 10
  d2 = (num // 10) % 10
  d3 = (num // 100) % 10
  displayBit(1, d1, 0)
  displayBit(2, d2, 0)
  displayBit(3, d3, 1)

def read_adc_avg():
  total = 0
  for _ in range(MEASURE_SAMPLES):
    total += adc.read()
    time.sleep_ms(2)
  return total / MEASURE_SAMPLES

def calibrate_baseline():
  total = 0
  for _ in range(WARMUP_SAMPLES):
    total += read_adc_avg()
  return total / WARMUP_SAMPLES

def show_promille(value):
  scaled = int(round(value * 100))
  if scaled < 0:
    scaled = 0
  elif scaled > 999:
    scaled = 999
  ShowNum(scaled)
  displayDot(3, 1)

InitDigitalTube()
baseline = calibrate_baseline()
ema_promille = 0.0

while True:
  raw = read_adc_avg()
  if raw <= baseline + NOISE_DEADZONE:
    baseline = 0.005 * raw + 0.995 * baseline
  delta = raw - baseline
  if delta < NOISE_DEADZONE:
    delta = 0
  elif delta > MAX_DELTA:
    delta = MAX_DELTA
  promille = (delta / MAX_DELTA) * PROMILLE_MAX
  ema_promille = EMA_ALPHA * promille + (1 - EMA_ALPHA) * ema_promille
  show_promille(ema_promille)
  if ema_promille >= ALARM_PROMILLE:
    buzzer.value(1)
  else:
    buzzer.value(0)
  time.sleep_ms(100)
