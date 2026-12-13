import serial
import struct
import csv
import time

from functools import reduce
from operator import xor

# ========================================
# CONFIGURATION
# ========================================
PORT = "COM8"
BAUDRATE = 115200

ser = serial.Serial(
    PORT,
    BAUDRATE,
    timeout=1
)

print("=" * 60)
print("VIBRA-X | INDUSTRIAL CONDITION MONITORING")
print("=" * 60)
print("Connected to:", PORT)
print("Waiting for FPGA data...")

buffer = bytearray()

start_time = time.monotonic()

last_id = None
lost_samples = 0
invalid_frames = 0

try:

    with open(
        "vibration_data.csv",
        "w",
        newline=""
    ) as file:

        writer = csv.writer(file)

        writer.writerow([
            "Time_s",
            "Sample_ID",
            "X_mg",
            "Y_mg",
            "Z_mg",
            "RMS_mg",
            "Peak_mg",
            "Status"
        ])

        while True:

            buffer.extend(
                ser.read(ser.in_waiting or 1)
            )

            while True:

                pos = buffer.find(b"\xAA\x55")

                if pos == -1:

                    buffer[:] = (
                        buffer[-1:]
                        if buffer.endswith(b"\xAA")
                        else b""
                    )

                    break

                if pos > 0:
                    del buffer[:pos]

                if len(buffer) < 15:
                    break

                packet = bytes(buffer[:15])

                checksum = reduce(
                    xor,
                    packet[2:14],
                    0
                )

                if checksum != packet[14]:

                    invalid_frames += 1

                    del buffer[0]

                    continue

                del buffer[:15]

                sample_id, x, y, z, rms, peak = (
                    struct.unpack(
                        "<HhhhHH",
                        packet[2:14]
                    )
                )

                if last_id is not None:

                    gap = (
                        sample_id - last_id - 1
                    ) % 65536

                    lost_samples += gap

                last_id = sample_id

                t = time.monotonic() - start_time

                if rms < 50:
                    status = "NORMAL"

                elif rms < 150:
                    status = "WARNING"

                else:
                    status = "DANGER"

                writer.writerow([
                    round(t, 6),
                    sample_id,
                    x,
                    y,
                    z,
                    rms,
                    peak,
                    status
                ])

                if sample_id % 20 == 0:

                    file.flush()

                    print(
                        f"ID={sample_id:5d} | "
                        f"X={x:5d} | "
                        f"Y={y:5d} | "
                        f"Z={z:5d} | "
                        f"RMS={rms:4d} mg | "
                        f"PEAK={peak:4d} mg | "
                        f"{status}"
                    )

except KeyboardInterrupt:

    print("\nAcquisition stopped.")

finally:

    ser.close()

    print("Lost samples:", lost_samples)
    print("Invalid frames:", invalid_frames)
    print("CSV file saved.")