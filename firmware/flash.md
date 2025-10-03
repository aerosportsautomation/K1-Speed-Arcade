1. Install the flash tool 

```
pip3 install esptool

```
2. Flash the Firmware

For Windows:

```
cmdesptool.py --port COM3 erase_flash
esptool.py --chip esp32 --port COM3 write_flash -z 0x1000 firmware.bin

```


For Linux/Mac:

```

esptool.py --port /dev/ttyUSB0 erase_flash
esptool.py --chip esp32 --port /dev/ttyUSB0 write_flash -z 0x1000 firmware.bin

```