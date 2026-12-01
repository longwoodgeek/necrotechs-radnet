# Multiband and legacy interoperability — ratified 2026-12-01
Ratified architectural direction by SysOp R&I. Individual requirement identifiers pending registry reconciliation. Implementation and verification pending.

- Advertise interface directionality: receive-only, transmit-only, bidirectional; distinguish hardware capability from authorized operation.
- Enforce applicable service, frequency, mode, licensing, bandwidth, identification and traffic policy before transmission. Unknown authorization fails closed. Do not route encrypted private traffic over amateur radio by default.
- Support passive ingestion of appropriate public weather and other information feeds, preserving provenance, freshness and uncertainty.
- Select eligible transports considering bandwidth, latency, congestion, energy and regulatory compatibility.
- Support documented legacy protocols through adapters, without requiring legacy equipment to implement the modern core.
- Support simulation, dummy loads and suitably attenuated conducted RF tests; validate hardware limits and lawful operation.

## Legacy protocols and equipment
MFJ-1278 is explicitly designated a legacy multimode TNC interoperability research platform. Evaluate AX.25 packet and documented supported modes, host serial interface, firmware and radio compatibility. Preserve original manuals/configuration and distinguish legacy protocol traffic from native RadNet messages. FT-1802 with BuxComm Rascal is a candidate software modem platform (Dire Wolf). KV4P is a portable VHF candidate. TS-520 is a refurbishment candidate; verify high-voltage safety, mode/interface suitability and stability before RF testing. Technician 10m data privileges are limited to 28.0–28.3 MHz; do not infer hardware readiness from license privileges.

## Research sequence
Existing 915 MHz LoRa baseline; RTL-SDR weather ingestion; FT-1802/Rascal; MFJ-1278; KV4P; TS-520 and lawful HF testing; General upgrade; LinHT/FART and other bands. FART is a research candidate, not an implemented dependency. Validate current FCC rules and equipment authorization before on-air testing. No specific frequency/channel is authorized by this document.

Acceptance evidence proposed: RX-only cannot transmit; policy blocks prohibited traffic; public feed provenance survives ingestion; simulated congestion and transport changes preserve progress; legacy adapter exchanges documented frames without falsely claiming native compatibility. No new tests executed.
