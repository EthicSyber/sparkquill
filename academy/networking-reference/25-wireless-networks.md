---
title: Wireless networks
group: Wireless
summary: The three bands, channels and their width, signal and noise, what disturbs Wi-Fi, and WPA2 and WPA3.
decks: [wireless-networking]
labs: [windows-wifi-client]
tags: [networking, wireless, wpa3, ccna]
---
Wi-Fi replaces the cable with radio. Three things change:

- **The air is shared.** Everybody on a channel takes turns, and only one can send at a time.
- **The signal gets weaker** with distance and with every wall.
- **Everybody nearby can listen.** So encryption is not optional.

An access point (AP) announces a network name, the **SSID**. One AP can offer several SSIDs, each in its own VLAN. Each radio has its own MAC address for each SSID, the **BSSID**. That is how a client tells two APs with the same name apart.

## The three bands

| Band | Good at | Weak at |
|---|---|---|
| **2.4 GHz** | reach, walls | three usable channels, and much interference |
| **5 GHz** | speed, many channels | less reach |
| **6 GHz** | the most room, no old devices | the least reach, only Wi-Fi 6E and newer |

| Name | Standard | Bands |
|---|---|---|
| Wi-Fi 4 | 802.11n | 2.4 and 5 GHz |
| Wi-Fi 5 | 802.11ac | 5 GHz |
| Wi-Fi 6 | 802.11ax | 2.4 and 5 GHz |
| Wi-Fi 6E | 802.11ax | the same, and 6 GHz |
| Wi-Fi 7 | 802.11be | 2.4, 5 and 6 GHz |

Which channels you may use depends on the country.

## Channels

In the 2.4 GHz band the channel numbers are 5 MHz apart, but a signal is about 20 MHz wide. So neighbors overlap. Only **1, 6 and 11** are far enough apart to work next to each other.

```text
channel   1    2    3    4    5    6    7    8    9    10   11
          [-- 1 ----]   [-------- 6 ---------]   [--- 11 ----]
```

In the 5 and 6 GHz bands, 20 MHz channels don't overlap. You can join them into wider ones:

| Width | Use |
|---|---|
| 20 MHz | always on 2.4 GHz, and in very crowded places |
| 40 MHz | a common choice for offices on 5 GHz |
| 80 MHz and more | few APs, or the 6 GHz band |

A channel of 80 MHz is faster for one client, but it uses up four small ones. In an office with 30 APs, that leaves too few to keep neighbors apart.

> [!NOTE]
> Some 5 GHz channels are shared with radar. An AP that hears radar there must leave the channel at once (**DFS**). If clients drop now and then near an airport or a harbor, look at this first.

## Signal and noise

Signal strength is measured in **dBm**. The values are negative, and nearer to zero is stronger.

- **RSSI** is how strong the signal arrives.
- **SNR** is how far the signal is above the noise, in dB. More is better.

| RSSI | What to expect |
|---|---|
| -45 dBm | next to the AP |
| -67 dBm | a usual target for voice and video |
| -80 dBm | slow and unreliable |

3 dB less is half the power, and 10 dB less is a tenth.

A signal of -60 dBm with noise at -90 dBm has an SNR of 30 dB, which is good. The same signal with noise at -70 dBm has only 10 dB, which is poor. For voice, plan for 25 dB or more.

## What disturbs Wi-Fi

| Problem | Cause | What helps |
|---|---|---|
| **Co-channel** interference | two APs on the same channel hear each other and take turns | different channels, less power |
| **Adjacent-channel** interference | overlapping channels, such as 1 and 3 | only 1, 6 and 11 |
| Other devices | microwave ovens, Bluetooth, cordless phones at 2.4 GHz | 5 or 6 GHz |
| Absorption | concrete, water, people | another place for the AP, or one more |
| Reflection | metal shelves, mirrors | a survey, other antennas |

> [!PITFALL]
> More transmit power is rarely the answer. The client hears the AP better, but the AP doesn't hear the client's small radio any better. And the AP now disturbs more of its neighbors.

A **site survey** measures the signal in the real building. Do one before you buy, and again after the installation.

## Security

| Standard | Encryption | Today |
|---|---|---|
| WEP | RC4 | broken, never use it |
| WPA | TKIP | outdated, don't use it |
| **WPA2** | AES-CCMP | still common |
| **WPA3** | AES, with protected management frames | use it where the clients can |

Each of WPA2 and WPA3 has two modes:

| | Personal | Enterprise |
|---|---|---|
| Who logs in | everybody, with one password | each person, with their own account |
| Checked by | the AP | a **RADIUS** server, through 802.1X |
| Someone leaves | change the password everywhere | close one account |

WPA2-Personal has a weak spot. An attacker can record a login and then guess passwords at home, as fast as the hardware allows. WPA3-Personal uses **SAE** instead, where each guess needs a new try with the network.

An open network encrypts nothing. **Enhanced Open** (OWE) keeps it free of passwords but encrypts the traffic.

> [!NOTE]
> The 6 GHz band allows only WPA3 or Enhanced Open. A client that knows only WPA2 can't use it, even if the radio could.

## Slow or no Wi-Fi: check in this order

1. **Which network?** Right SSID, not the guests' one?
2. **Which band and channel?** 2.4 GHz with a strong 5 GHz signal nearby is a hint.
3. **How good is the signal?** Compare RSSI and SNR with the table above.
4. **Does the login work?** Wrong password, expired account, or a security mode that the client doesn't know.
5. **Is there an address?** 169.254.something means no answer from DHCP. From here on it is a normal network problem.

On Windows, `netsh wlan show interfaces` answers the first three.

## Check yourself

:::answer Your neighbor's AP is on channel 6. You move yours from 6 to 4. Is that better?
No, worse. 4 and 6 overlap, so the two disturb each other and can't even take turns properly. Use 1 or 11.
:::

:::answer RSSI is -58 dBm, and calls still break up. What do you check next?
The SNR and how busy the channel is. A strong signal in loud noise is still a poor link.
:::

:::answer Why does a company choose Enterprise mode, although it needs a server?
Everyone has their own login. When someone leaves or loses a laptop, you close one account, and nobody else notices.
:::
