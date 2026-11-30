# LFD3K-SM LoRa calls into the v0.8 listener, 2026-11-29

Status: **two clean LoRa calls out of three on v0.8, and one Wi-Fi call.** Not a range, throughput, reliability, regulatory or emergency-service result.

## What was tested

- **RadNet, calls 1 and 2:** commit `305c01d` (this PR merged with `feature/founding-users-v0.8` at `8ec861a`), Windows 11, `python -m radnet serve --bind <lan-address> --port 2323 --encoding cp437`. Read-only, no authentication.
- **RadNet, call 3 and the Wi-Fi call:** commit `c9c8faf` (adds the caller connected screens) merged locally with PR #9's fixes, so not exactly this PR's code. Same options.
- **Dialing side:** Heltec V3 running LFD3K-SM, on a Linux host. `S30=22` (22 dBm reported at the antenna).
- **Answering side:** Heltec V4 running LFD3K-SM, with `AT+FWD=RADNET,<lan-address>,2323,T`, `AT+PUB=RADNET` and `ATS0=1`, not saved. `S30=2` (about 14 dBm reported out). It bridged the radio call to the listener over the LAN.
- **Not recorded:** location, distance, antennas. The radio frequency was not read back. The two radios ran at different transmit powers.
- **Journal:** a scratch copy with test data only. "Longwood" and "tester" are made-up author labels typed for the test, and "Bridged post" is a test post with an AXIS origin. None of it is real station or BBS content.
- **Method:** a script typed the menu choices on the V3's serial port and waited for each expected prompt. The results were read from the logs afterwards.

Other software on the dialing host normally uses the V3. It was stopped for each call (72 s, 36 s and 22 s) and restarted afterwards.

## Call 1: the menus worked, the test script did not finish

1. Connected about 1.5 s after dialing: `CONNECT LORA SF9 BW500 7031/ARQ/LZ`. Station Status: `kind=radio tier=SF9 bps=7031 snr=11.0 rssi=-35`.
2. 7031 bps is not below the plain-text cutoff, so this session had ANSI color.
3. Status, capability registry, boards, a post and the post refusal all worked.
4. The script opened the bridged board and waited for `via AXIS, unverified` on the post list. The terminal shows that label on the board list and inside the post, not on the post list, so the script timed out after 45 s. **The test script was wrong. RadNet had already answered.**
5. With the caller idle, the link switched between SF9 and SF8 about every 13 s until the call was dropped. `NO CARRIER` on the V4.

The script was corrected and run over loopback before the second call.

![Call 1 connect](images/call1-1-connect.png)
![Call 1 script timeout](images/call1-2-script-timeout.png)
![Call 1 answering side](images/call1-3-v4-answer.png)

## Call 2: clean

1. **Connect:** `CONNECT LORA SF10 BW500 3906/ARQ/LZ` about 1.5 s after dialing. The modem printed `TRAINING SNR -8.3 dB`.

   ![Connect](images/call2-1-connect.png)
2. **Station Status:** `kind=radio tier=SF10 bps=3906 snr=12.3 rssi=-36` (modem-reported, unverified). Plain text, as designed below 7031 bps.

   ![Status](images/call2-2-status.png)
3. **Capability registry:** opened and returned. It said `LORA TRANSPORT NOT CONNECTED` to this caller, which `c9c8faf` fixes (call 3).

   ![Capabilities](images/call2-3-capabilities.png)
4. **Boards and a local post:** the board list shows `AXIS Net [via AXIS, unverified]`.

   ![Boards](images/call2-4-boards-and-post.png)
5. **Posting refused** by the read-only listener.

   ![Refused](images/call2-5-posting-refused.png)
6. **Bridged post:** `By tester [UNVERIFIED] [via AXIS, unverified]`.

   ![Bridged post](images/call2-6-bridged-post.png)
7. **New board refused, then disconnect:** the link had retrained to SF9, so the last menu came back in color. `Disconnecting`, then `NO CARRIER`. About 20 s from connect.

   ![Disconnect](images/call2-7-refused-and-disconnect.png)
8. **Afterwards:** V3 settings unchanged, V4 back to `PUB NONE`, `FWD 0`, `S0=0`. The journal still held the same 4 events.

   ![V3 after](images/call2-8-v3-after.png)
   ![V4 answer](images/call2-9-v4-answer.png)
   ![V4 restored](images/call2-10-v4-restored.png)
   ![Listener](images/listener.png)

## Wi-Fi call: caller connected screens

The V4 dialed the listener over the LAN (`CONNECT WIFI TCP`). Station Status and the capability registry said `CONNECTED / WI-FI MODEM (MODEM-REPORTED)`, `LORA TRANSPORT` stayed `NOT CONNECTED`, and the listener announced the caller.

![Wi-Fi call](images/wifi-call.png)

## Call 3: caller connected screens over LoRa, clean

One short call, first try, after a loopback dry run. Only status, the capability registry and disconnect were walked.

1. **Connect:** `CONNECT LORA SF9 BW500 7031/ARQ/LZ` about 1.5 s after dialing.

   ![Connect](images/call3-1-connect.png)
2. **Station Status:** `Caller: CONNECTED / LORA SF9 7031 BPS (MODEM-REPORTED)`, modem-reported snr 11.3 and rssi -35.

   ![Status](images/call3-2-status.png)
3. **Capability registry:** the `CALLER` row says the same, and `LORA TRANSPORT` says `CALLER CONNECTED (MODEM-REPORTED)`. `LIVE VERIFICATION: NONE` is still there. The serial log splits that row across two lines.

   ![Capabilities](images/call3-3-capabilities.png)
4. **Disconnect:** `NO CARRIER`.

   ![Disconnect](images/call3-4-disconnect.png)
5. **Listener and answering V4:** the listener announced the caller once.

   ![Listener](images/call3-5-listener.png)
   ![V4 answer](images/call3-6-v4-answer.png)
6. **Afterwards:** V3 settings unchanged, V4 back to `PUB NONE`, `FWD 0`, `S0=0`. The journal still held the same 4 events.

## What this does not cover

- The Doorbell. It is loopback-only, so no radio caller can reach it. Its label fix is covered by `tests/test_remote_origin.py` only.
- The caller connected screens over the air on the slower SF10 plain-text link, posting, and more than one caller. PR #9 was in the code for call 3 and the Wi-Fi call, but its fixes were not exercised there.

## Logs and images

- [`logs/`](logs/) holds every log from the hardware calls: `v08-call*` and `v08-wifi-*` for the calls above (`v08-listener.txt` covers calls 1 and 2, `v08-v4-before.txt` is before call 1), and `v05-*` for the four LoRa calls and one Wi-Fi call made on 2026-11-28 on the v0.5-based branch. `v05-call1-v3-dial.txt` is incomplete: a logging mistake lost most of it. In `v05-call1` and `v05-call2` other software was sharing the V3's port, which is why those V3 logs have holes and stray `+++` and `ATH` lines.
- **Redacted:** LAN addresses (`<lan-address>`), the Wi-Fi name (`<ssid>`), the modems' id suffixes (`AXISMODEM-V3`, `AXISMODEM-V4`) and the name of the host software (`HOST_APP`). Escape bytes are written as `<ESC>` and NUL and carriage return bytes were removed. Bytes that are not valid UTF-8 would show as a replacement character.
- The images are drawn from these logs. They are not photographs or screen captures. Lines starting with `>>` are what the script sent, `<<` what the modem returned, and `ok waiting` and `TIMEOUT` are the script's own notes.
