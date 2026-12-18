# Tactical Communication Relay Node
### Project G4 · Ground · T-SATS Aligned

A portable LoRa-based tactical communication system designed to enable communication between multiple nodes through wireless packet transmission, relay forwarding, and intelligent routing.

## 📌 Project Overview

The Tactical Communication Relay Node is a portable communication prototype developed to explore reliable communication between distributed ground units, particularly in situations where conventional communication infrastructure or direct connectivity may be unavailable.

The system uses LoRa wireless communication to exchange messages between multiple nodes. It incorporates packet forwarding, multi-hop communication, routing mechanisms, and a laptop-based monitoring dashboard to demonstrate network connectivity and communication performance.

The project is aligned with the broader concept of tactical communication systems and the Indian Army's Tactical Communication System (TCS) objectives.

## 🎯 Objectives

- Develop a portable, ground-based communication relay system.
- Establish wireless communication using LoRa modules.
- Demonstrate multi-node and multi-hop message transmission.
- Implement packet identification, forwarding, and duplicate suppression.
- Explore AODV-based routing and Q-learning-based route selection.
- Develop a dashboard for communication and network monitoring.
- Design a compact mechanical enclosure with a tripod mounting arrangement.

## 🏗️ System Architecture

The prototype consists of three primary nodes:

| Component | Function |
|---|---|
| Node 1 | User-side communication node |
| Node 2 | User-side communication and relay node |
| Node 3 | ESP32-based LoRa gateway |
| Laptop | Python Flask monitoring dashboard |

The system uses a combination of microcontrollers, LoRa transceivers, and software-based monitoring to demonstrate communication between connected nodes.

## 🔧 Hardware Components

- ESP32 Development Board
- Raspberry Pi Pico W / Raspberry Pi-based development hardware
- SX1276 LoRa transceiver modules
- LoRa antennas
- TFT display
- OLED display
- Microphone and audio components
- Rechargeable Li-Po battery
- TP4056 charging and protection module
- Voltage regulation circuitry
- Custom-designed enclosure and tripod structure

*The exact hardware configuration may vary between node revisions.*

## 💻 Software and Technologies

| Technology | Application |
|---|---|
| Python | Dashboard and software development |
| Arduino IDE / C++ | ESP32 firmware |
| MicroPython | Raspberry Pi Pico W firmware |
| Flask | Web-based monitoring dashboard |
| LoRa | Wireless communication |
| AODV | Route discovery and routing concepts |
| Q-Learning | Experimental intelligent route selection |
| CAD | Mechanical enclosure and tripod design |

## 📡 Communication and Routing

The system explores wireless packet transmission and relay-based communication.

Key communication features include:

- Packet-based message transmission.
- Unique packet identification.
- Time-to-Live (TTL) handling.
- Duplicate packet suppression.
- Acknowledgement-based communication.
- Multi-hop forwarding.
- Link-quality-based routing experiments.

Two routing approaches are explored:

**1. AODV-Based Routing**

An on-demand routing approach that discovers routes when communication is required.

**2. Q-Learning-Based Routing**

An experimental reinforcement learning approach that explores route selection using parameters such as signal strength (RSSI), battery level, hop count, and link history.

## 🎙️ Voice Communication

The project also explores audio-based communication and voice-related functionality, including microphone input, speech recognition, push-to-talk interaction, and audio output.

## 🖥️ Monitoring Dashboard

A Python Flask-based dashboard is developed to provide a visual interface for monitoring the communication system.

Planned and implemented monitoring capabilities include:

- Node connectivity status.
- Message transmission and reception.
- Source and destination selection.
- Packet information.
- Network topology visualization.
- Communication monitoring.

## ⚙️ Mechanical Design

The physical node enclosure was designed using CAD software with portability and practical deployment in mind.

Design considerations include:

- Compact structural enclosure.
- Aluminium frame construction.
- Display and antenna mounting.
- Accessible communication controls.
- Battery and electronics integration.
- Tripod mounting mechanism.

## 🧪 Testing and Demonstration

The prototype is developed and tested through hardware and software experiments involving:

- LoRa transmission and reception.
- Node-to-node communication.
- Packet forwarding and relay behaviour.
- Multi-hop communication experiments.
- Signal strength monitoring.
- Routing algorithm comparisons.
- Network failure and recovery experiments.

The currently tested communication range is approximately **100 metres**, depending on environmental conditions and antenna placement.

## 🚀 Future Improvements

- Improve wireless communication range and reliability.
- Optimize battery consumption and power management.
- Improve routing performance under changing network conditions.
- Complete and enhance the real-time monitoring dashboard.
- Improve voice communication quality.
- Strengthen enclosure protection and portability.
- Conduct larger-scale multi-node testing.

## 👨‍💻 Project Information

- **Project:** Tactical Communication Relay Node
- **Project ID:** G4
- **Academic Semester:** Semester 3
- **Domain:** Embedded Systems, Wireless Communication, Artificial Intelligence and Robotics
- **Development:** Hardware, Firmware, Software and Mechanical Design

## 📄 Note

This project is an academic prototype developed for engineering research and demonstration. Its communication range and performance are subject to hardware configuration and testing conditions.

---

**Built as part of Semester 3 Engineering Project – Project G4.**
