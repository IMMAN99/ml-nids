# Phase 4 Feature Selection & 10-Class Behavioral Outline

> **Status:** Phase 4a (domain selection) — frozen Dec 10, 2026. Reviewed and corrected; see section 5 for the changes.
> Source file: [`Phase_4a_Feature_Selection_domain.docx`](Phase_4a_Feature_Selection_domain.docx) · Machine-readable list: [`reports/features_domain42.csv`](../reports/features_domain42.csv)
> Used in **Round 1** of Phase 6. Phase 4b (data-driven selection, [`notebooks/03_features.ipynb`](../notebooks/03_features.ipynb)) runs after Round 1.


## 1. Chosen Domain-Priority Attributes (42 Unique Features)

### Alphabetical Master List (42 Unique Features)

- active_mean
- avg_fwd_bulk_rate
- bwd_ack_flag_percentage_in_total
- bwd_packets_count
- bwd_rst_flag_counts
- bwd_syn_flag_counts
- bwd_syn_flag_percentage_in_total
- bytes_rate
- down_up_rate
- duration
- fin_flag_percentage_in_total
- fwd_ack_flag_percentage_in_total
- fwd_bulk_total_size
- fwd_init_win_bytes
- fwd_packets_IAT_max
- fwd_packets_rate
- fwd_payload_bytes_mean
- fwd_payload_bytes_median
- fwd_payload_bytes_std
- fwd_syn_flag_counts
- handshake_duration
- idle_max
- idle_mean
- incomplete_handshake
- mean_bwd_header_bytes_delta_len
- mean_bwd_packets_delta_time
- mean_fwd_packets_delta_len
- mean_fwd_packets_delta_time
- mode_bwd_header_bytes_delta_len
- packet_IAT_std
- packets_count
- packets_IAT_cov
- packets_rate
- psh_flag_percentage_in_total
- rst_flag_counts
- rst_flag_percentage_in_total
- std_bwd_header_bytes_delta_len
- std_fwd_packets_delta_len
- std_fwd_packets_delta_time
- std_fwd_payload_bytes_delta_len
- subflow_fwd_packets
- syn_flag_percentage_in_total

### Decoder Key: Short Forms & Statistical Suffixes

Every NTLFlowLyzer column name is built by combining a **Direction Prefix**, a **Metric Name**, and a **Statistical Suffix**:

- **Direction Prefixes:**
  - fwd **(Forward):** Traffic flowing from the client/attacker → server/victim.
  - bwd **(Backward):** Traffic flowing from the server/victim → client/attacker.
  - **(No prefix):** Combined bidirectional flow (both fwd and bwd packets together).
- **Protocol & Unit Short Forms:**
  - pckts / packets: Network packets.
  - hdr: TCP/IP packet header (control metadata: sequence numbers, flags, window size—excludes application payload).
  - payload: Application data bytes inside the TCP segment (excludes headers).
  - dl **(Delta-Length):** Size difference between two consecutive packets: Size(P[i+1]) − Size(P[i]).
  - dt / delta_t **(Delta-Time):** Time difference between two consecutive packets in a specific direction.
  - iat **(Inter-Arrival Time):** Time elapsed between consecutive packet arrivals at the destination.
  - win: TCP Window size (the receive buffer capacity advertised by the host).
  - fbulk / bbulk: Forward Bulk / Backward Bulk (bursts of ≥ 5 consecutive packets sent within 1 second).
  - sf / subflow: Sub-flow (a mini-session split whenever an inter-packet gap exceeds 1 second).
  - cnt / %\_in_total / %\_in_fwd / %\_in_bwd: Flag count, percentage relative to all flags in the flow, or percentage relative to flags in one direction.
- **Statistical Suffixes (Computed Over the Packets in Each Flow):**
  - min / max: Minimum and maximum observed value in the flow.
  - mean / med / mode: Arithmetic average, median (50th percentile), and most frequent value.
  - std / var: Standard deviation and variance (measures whether values are robotic/constant vs. human/irregular).
  - skew **(Skewness):** Asymmetry of the distribution (whether outliers pull toward very large or very small values).
  - cov **(Coefficient of Variation):** std / mean (scale-free measure of relative variability).

## 2. All 10 Target Classes (Benign + 9 Attacks) & Their Classifying Attributes

In BCCC-CSE-CIC-IDS2018, no single attribute alone proves a flow is malicious because benign and attack distributions overlap in 1D space. Models identify Benign vs. specific attack types by evaluating **multi-attribute combinations ("Super Features" / decision tree paths)** across these exact columns:

| **\#** | **Class Label**                                   | **Chosen Identifying Attributes**                                                                                                                                                                                               | **How These Attributes Identify Benign vs. Specific Attack Behavior**                                                                                                                                                                                                                                                                                                                                                                                                             |
|--------|---------------------------------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| **1**  | **Benign** *(Normal Traffic)*                     | bwd_ack_flag_percentage_in_total, fwd_ack_flag_percentage_in_total, down_up_rate, packet_IAT_std, active_mean, idle_mean, incomplete_handshake, std_fwd_packets_delta_len                                                       | Completes standard 3-way TCP handshakes (incomplete_handshake == 0), maintains balanced bidirectional ACK exchanges (down_up_rate near 1), and exhibits organic human variance in packet inter-arrival times (packet_IAT_std \> 0) and active/idle reading cycles.                                                                                                                                                                                                                |
| **2**  | **DDoS_HOIC** *(Volumetric HTTP Flood)*           | packets_rate, fwd_packets_rate, std_fwd_packets_delta_len, fwd_bulk_total_size, avg_fwd_bulk_rate, down_up_rate, incomplete_handshake                                                                                           | Multi-threaded HTTP flood. In our data the median flow is short (0.0017 s, 9 packets, 1,008 payload bytes) and its packets_rate median (1.19) is close to Benign (0.40), so speed alone does not identify it. About 50% of its flows have an incomplete handshake (each connection is likely recorded as two flows), and its fwd_init_win_bytes median is 65535. Bulk and packet-size-variance features are candidates to confirm in Phase 4b.                                    |
| **3**  | **DoS_HULK** *(Obfuscated HTTP Flood)*            | packets_rate, fwd_packets_rate, bytes_rate, std_fwd_payload_bytes_delta_len, mean_fwd_packets_delta_len, fin_flag_percentage_in_total, psh_flag_percentage_in_total, incomplete_handshake                                       | Randomized HTTP GET flood that evades caching. In our data: median 10 packets, 4.4 s, 1,286 payload bytes, packets_rate 2.29 (Benign 0.40); handshakes almost always complete (1.17% incomplete). Payload Delta-Length variance (std_fwd_payload_bytes_delta_len \> 0) is the expected separator from static floods; confirm in Phase 4b.                                                                                                                                         |
| **4**  | **DDoS_LOIC_HTTP** *(Static HTTP Flood)*          | packets_rate, fwd_packets_rate, duration, fwd_payload_bytes_std, std_fwd_payload_bytes_delta_len, syn_flag_percentage_in_total, bwd_packets_count, incomplete_handshake                                                         | Static HTTP flood. In our data its medians are almost the same as Benign (9 packets, 984 payload bytes, packets_rate 0.41 vs 0.40, fwd_init_win_bytes 8192 like Benign), but its flows last longer (22 s vs 0.75 s) and handshakes complete (0.07% incomplete). Expect the most confusion with Benign; low payload variance (fwd_payload_bytes_std, std_fwd_payload_bytes_delta_len) is the candidate separator to test in Phase 4b.                                              |
| **5**  | **Bot** *(C2 Botnet Beaconing)*                   | packet_IAT_std, packets_IAT_cov, std_fwd_packets_delta_time, bwd_ack_flag_percentage_in_total, fwd_payload_bytes_mean, fwd_payload_bytes_std, fwd_syn_flag_counts, incomplete_handshake                                         | Completes normal TCP handshakes (causing bwd_ack_flag_percentage_in_total to resemble Benign traffic), but betrays automated Command-and-Control polling through robotic, periodic inter-arrival timers (packet_IAT_std ≈ 0, packets_IAT_cov ≈ 0) and fixed small status payloads.                                                                                                                                                                                                |
| **6**  | **Brute_Force_FTP** *(Automated FTP Login)*       | incomplete_handshake, bwd_syn_flag_counts, fwd_syn_flag_counts, rst_flag_percentage_in_total, fin_flag_percentage_in_total, std_fwd_packets_delta_len, bwd_rst_flag_counts                                                      | Repeatedly submits cleartext USER/PASS credential pairs over TCP port 21—creating repetitive, low-variance credential packet sizes (std_fwd_packets_delta_len ≈ 0), incomplete_handshake == 1, and spikes in rst_flag_percentage_in_total and bwd_rst_flag_counts from rejected logins.                                                                                                                                                                                           |
| **7**  | **Brute_Force_SSH** *(Automated SSH Login)*       | handshake_duration, incomplete_handshake, bwd_syn_flag_counts, fwd_payload_bytes_median, bwd_rst_flag_counts, rst_flag_percentage_in_total, packets_count                                                                       | Executes repeated encrypted SSH key-exchange and authentication loops—separated from FTP by consistent handshake_duration, fixed packets_count per login cycle, uniform encrypted payload medians (fwd_payload_bytes_median), and server RST rejections.                                                                                                                                                                                                                          |
| **8**  | **DoS_SlowHTTP** *(Slow Body / Slow Read)*        | incomplete_handshake, duration, idle_mean, idle_max, fwd_packets_IAT_max, bytes_rate, fwd_payload_bytes_mean, subflow_fwd_packets                                                                                               | The SlowHTTPTest tool is designed to stall connections, but in this dataset each SlowHTTP flow is tiny: median 2 packets, about 3 microseconds, 0 payload bytes, packets_rate about 699,000, and 100% incomplete handshakes. It is separated from Benign by incomplete_handshake, near-zero duration, zero payload and very high packets_rate, not by long duration or idle time. Brute_Force_FTP shows the same pattern, so Phase 4b must find features that separate these two. |
| **9**  | **DoS_Golden_Eye** *(HTTP Keep-Alive Exhaustion)* | active_mean, idle_mean, mean_fwd_packets_delta_time, psh_flag_percentage_in_total, fwd_payload_bytes_std, mean_bwd_packets_delta_time, incomplete_handshake                                                                     | Exhausts web server worker threads via randomized HTTP Keep-Alive and Cache-Control headers—identified by elevated psh_flag_percentage_in_total, variable HTTP header payload sizes (fwd_payload_bytes_std \> 0), and sustained active_mean intervals.                                                                                                                                                                                                                            |
| **10** | **DoS_Slowloris** *(Partial Header Drip)*         | fwd_init_win_bytes, mode_bwd_header_bytes_delta_len, mean_bwd_header_bytes_delta_len, std_bwd_header_bytes_delta_len, bwd_syn_flag_percentage_in_total, bwd_ack_flag_percentage_in_total, rst_flag_counts, incomplete_handshake | Holds hundreds of half-open sockets by dripping partial HTTP request headers without sending the terminating CRLF—producing near-zero bwd_ack_flag_percentage_in_total, distinctive backward header Delta-Length shifts (std_bwd_header_bytes_delta_len \> 0), specific fwd_init_win_bytes, and periodic rst_flag_counts timeouts.                                                                                                                                                |

### 2.1 How Attribute Combinations ("Super Features" & Tree Splits) Identify Attacks

Both the paper's Relation Extraction / Super Features (Section 4.3.2 & Section 6.1) and your Decision Tree / Random Forest / XGBoost models classify records by checking multi-attribute combinations simultaneously:

| **Attack Class**                        | **Combined Attribute Rule (Relation Extraction)**                                                                | **Why Each Individual Attribute Alone Is Not Enough (And Why Combining Them Works)**                                                                                                                                                                                                                              |
|-----------------------------------------|------------------------------------------------------------------------------------------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| **DoS_Slowloris**                       | fwd_syn_flag_counts (1–2) + bwd_syn_flag_counts (0–2) + std_bwd_header_bytes_delta_len \> 0 + fwd_init_win_bytes | Cited directly in Fig. 5 & Section 6.1 of the paper as a 2D "super feature": Benign and Brute_Force_SSH also have 1–2 SYN packets, but combining fwd_syn + bwd_syn + header Delta-Length (DL) isolates Slowloris's half-open partial-header drips.                                                                |
| **Bot**                                 | bwd_ack_flag_percentage_in_total (looks Benign) + packet_IAT_std ≈ 0 + fwd_payload_bytes_std ≈ 0                 | bwd_ack_flag_percentage_in_total matches normal web sessions, and low payload size happens in idle apps—but combining normal ACK ratios with robotic timer intervals (packet_IAT_std ≈ 0) exposes automated C2 heartbeats.                                                                                        |
| **DoS_HULK vs. DDoS_LOIC_HTTP**         | incomplete_handshake == 0 + std_fwd_payload_bytes_delta_len (\> 0 vs. ≈ 0) + duration                            | Both attacks complete their handshakes, and neither has an extreme packet rate in our data (median packets_rate 2.29 for HULK, 0.41 for LOIC). Payload Delta-Length variance (\> 0 for HULK, ≈ 0 for LOIC) is the expected separator, and median duration also differs (4.4 s vs 22 s). Confirm both in Phase 4b. |
| **DDoS_HOIC**                           | avg_fwd_bulk_rate (high) + std_fwd_packets_delta_len ≈ 0 + down_up_rate ≈ 0                                      | Normal large file uploads also have high avg_fwd_bulk_rate, so bulk rate alone causes false positives. Combining high bulk rate with zero packet-size variance and collapsed server replies (down_up_rate ≈ 0) proves a volumetric flood.                                                                         |
| **Brute_Force_FTP vs. Brute_Force_SSH** | incomplete_handshake (1 vs. 0.5) + bwd_rst_flag_counts \> 0 + handshake_duration + fwd_payload_bytes_median      | High RST flags occur in both password-guessing attacks. Combining RST flags with handshake_duration and fixed encrypted payload medians (fwd_payload_bytes_median) separates SSH key-exchange attempts from cleartext FTP login loops.                                                                            |
| **DoS_SlowHTTP**                        | incomplete_handshake == 1 + duration ≈ 0 + zero payload + very high packets_rate                                 | In our data SlowHTTP flows are 2-packet, microsecond-long, zero-payload flows with incomplete handshakes. Brute_Force_FTP has the same pattern, so this rule separates both from Benign but not from each other; Phase 4b must find what does.                                                                    |

## 3. The 14 Behavioral Column Families & Your 42 Chosen Attributes

Rather than listing 317 repetitive statistical suffixes (\_mean, \_std, \_var, \_med, \_mode, \_min, \_max, \_skewness, \_cov), every predictive column in your cleaned dataset belongs to one of the 14 NTLFlowLyzer feature categories plus your engineered handshake flag—with your **42 chosen Phase 4 attributes** mapped directly inside their respective families below:

| **\#** | **Feature Family**                                                   | **Chosen Phase 4 Attributes (42 Total)**                                                                                                                                                                                     | **What It Measures & Why It Separates Benign vs. Malicious**                                                                                                                                                                                                           |
|--------|----------------------------------------------------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| **1**  | **Handshake State (Engineered)** *(2 chosen)*                        | incomplete_handshake, handshake_duration                                                                                                                                                                                     | Checks whether the TCP 3-way handshake (SYN → SYN-ACK → ACK) finished (0) or aborted (1). Half-open floods and failed brute-force logins fail to complete handshakes, whereas normal browsing completes them.               |
| **2**  | **TCP Flag Counts (8 flags** × **3 directions)** *(4 chosen)* | fwd_syn_flag_counts, bwd_syn_flag_counts, rst_flag_counts, bwd_rst_flag_counts                                                                                                                                               | Counts SYN, ACK, FIN, RST, PSH, URG, ECE, and CWR packets in forward, backward, and total directions. Normal flows balance SYN → PSH/ACK → FIN; attacks flood SYN or trigger RST rejections.                                |
| **3**  | **Flag % in Total Flow** *(7 chosen)*                                | bwd_ack_flag_percentage_in_total, fwd_ack_flag_percentage_in_total, bwd_syn_flag_percentage_in_total, syn_flag_percentage_in_total, rst_flag_percentage_in_total, fin_flag_percentage_in_total, psh_flag_percentage_in_total | Ratio of a specific flag to all flags in the flow. Reported as ranked \#1 by Information Gain in Shafi et al. (2025) \[not yet verified in the paper\] because percentages stay invariant regardless of flow length.                                                   |
| **4**  | **Flag % in Direction** *(0 chosen directly)*                        | *(e.g.,* fwd_psh_flag_percentage_in_fwd_packets*,* bwd_rst_flag_percentage_in_bwd_packets*)*                                                                                                                                 | Ratio of a flag within only forward (client-to-server) or backward (server-to-client) packets. Exposes one-sided floods where the attacker keeps pushing packets while the server stops replying.                                                                      |
| **5**  | **Packet Delta-Length (DL)** *(2 chosen)*                            | std_fwd_packets_delta_len, mean_fwd_packets_delta_len                                                                                                                                                                        | Size difference between consecutive packets (Packet[i+1] − Packet[i]). Automated flood scripts send identical-sized packets (DL ≈ 0), whereas human web browsing varies packet sizes continuously.          |
| **6**  | **Payload Delta-Length (DL)** *(1 chosen)*                           | std_fwd_payload_bytes_delta_len                                                                                                                                                                                              | Size difference in the application data between consecutive packets. Separates static HTTP floods (DL ≈ 0) from randomized URL-parameter attacks like DoS_HULK (DL > 0).                                                                       |
| **7**  | **Header Delta-Length (DL)** *(3 chosen)*                            | mode_bwd_header_bytes_delta_len, mean_bwd_header_bytes_delta_len, std_bwd_header_bytes_delta_len                                                                                                                             | Change in TCP header sizes between consecutive packets (caused by TCP options/window scaling). Identifies low-and-slow header drip attacks like DoS_Slowloris.                                                                                                         |
| **8**  | **Header & Window Geometry** *(1 chosen)*                            | fwd_init_win_bytes                                                                                                                                                                                                           | Initial TCP receive window sizes and header byte lengths. Standard OS browsers advertise normal TCP windows, while custom attack tools hardcode tiny or static window sizes.                                                                                           |
| **9**  | **Payload Size Statistics** *(3 chosen)*                             | fwd_payload_bytes_mean, fwd_payload_bytes_std, fwd_payload_bytes_median                                                                                                                                                      | Distribution of actual data bytes sent and received. Separates zero-payload connection floods from data-heavy HTTP requests.                                                                                                                                           |
| **10** | **Transmission Rates & Asymmetry** *(6 chosen)*                      | packets_rate, fwd_packets_rate, bytes_rate, down_up_rate, packets_count, bwd_packets_count                                                                                                                                   | Packets/bytes per second, packet totals, and download-to-upload ratio. In our data the highest packets_rate medians belong to the tiny 2-packet flows (Brute_Force_FTP about 1,048,576 and DoS_SlowHTTP about 699,051), not to the DDoS floods (HOIC 1.19, LOIC 0.41). |
| **11** | **Active & Idle Time** *(4 chosen)*                                  | duration, active_mean, idle_mean, idle_max                                                                                                                                                                                   | Measures total flow span, periods of active packet exchange, and silence gaps. DoS_Slowloris flows are long (median 107 s vs Benign 0.75 s); DoS_SlowHTTP flows are not (median about 3 microseconds).                                                                 |
| **12** | **Inter-Arrival Time (IAT)** *(3 chosen)*                            | packet_IAT_std, packets_IAT_cov, fwd_packets_IAT_max                                                                                                                                                                         | Time intervals between consecutive packet arrivals at the destination. Human users have irregular pauses (packet_IAT_std \> 0); bots and scripts fire at robotic intervals (packet_IAT_std ≈ 0).                                                                       |
| **13** | **Packet Delta-Time (DT)** *(3 chosen)*                              | std_fwd_packets_delta_time, mean_fwd_packets_delta_time, mean_bwd_packets_delta_time                                                                                                                                         | Directional inter-packet spacing for forward and backward streams separately. Detects asymmetric server response delays under stress.                                                                                                                                  |
| **14** | **Bulk & Sub-flow Dynamics** *(3 chosen)*                            | fwd_bulk_total_size, avg_fwd_bulk_rate, subflow_fwd_packets                                                                                                                                                                  | Groups bursts of ≥ 5 packets sent within 1 second (Bulk) and splits flows whenever gaps exceed 1 second (Sub-flow). Separates sustained bulk data floods from multi-burst user sessions.                                                        |

### 3.5 Feature Behavioral Profiling: Benign vs. Malicious Signatures (42 Priority Attributes)

Before feeding the selected features into Decision Tree, Random Forest, and XGBoost in **Section 4**, each attribute's physical behavior is profiled across normal and attack traffic to verify how it separates **Benign** sessions from specific intrusions:

**A. Handshake State & Connection Setup Attributes**

| **Selected Attribute** | **Benign Record Behavior**                                                                                                | **Malicious Record Behavior & Which Attack Shows It**                                                                                                                                                                                                                                                                               |
|------------------------|---------------------------------------------------------------------------------------------------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| incomplete_handshake   | 0 (Complete) in ~63% of flows. Normal browsers finish SYN → SYN-ACK → ACK before requesting data. | 1 (Incomplete) in 50%–100% of flows for connection-starvation and credential-guessing attacks: **100%** in Brute_Force_FTP and DoS_SlowHTTP, **~50%** in DDoS_HOIC, Brute_Force_SSH, and Bot. Conversely, full-HTTP floods (DDoS_LOIC_HTTP at 0.14% and DoS_HULK at 1.25%) show 0 because they complete handshakes before flooding. |
| handshake_duration     | Short, consistent millisecond setup time matching standard network round-trip latency.                                    | Out-of-range (-1e9 sentinel) when handshakes never finish (Brute_Force_FTP, DoS_SlowHTTP), or distinct fixed multi-packet setup times during cryptographic key exchange in Brute_Force_SSH.                                                                                                                                         |

**B. Directional TCP Control Flag Counts & Percentages**

| **Selected Attribute**                                                       | **Benign Record Behavior**                                                                                           | **Malicious Record Behavior & Which Attack Shows It**                                                                                                                                                                     |
|------------------------------------------------------------------------------|----------------------------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| bwd_ack_flag_percentage_in_total                                             | High & steady. Every data block sent by the client or server is acknowledged in return.                              | Collapses toward **0%** in DoS_Slowloris and DDoS_HOIC because the attacker opens half-open sockets or floods requests without acknowledging server packets (Bot mimics Benign here, requiring IAT features to catch it). |
| fwd_ack_flag_percentage_in_total                                             | Balanced (~30%–50%). Client steadily acknowledges incoming web pages and file chunks.                                | Drops sharply in one-way volumetric floods (DDoS_HOIC, DDoS_LOIC_HTTP) where the attacker blasts forward requests without reading responses.                                                                              |
| fwd_syn_flag_percentage_in_total **&** fwd_syn_flag_counts                   | Low % (1 SYN per session). A legitimate session sends a single SYN to start and dozens of PSH/ACK packets afterward. | Spikes dramatically in DoS_Slowloris (multiple SYN retries opening parallel half-open sockets) and DDoS_LOIC_HTTP / Brute_Force_FTP (thousands of short flows dominated by SYN setup packets).                            |
| bwd_syn_flag_percentage_in_total **&** bwd_syn_flag_counts                   | Exactly 1 SYN-ACK reply per normal connection (low % of total flow).                                                 | 0 (no reply) when the victim server crashes or drops traffic under DDoS_HOIC / DoS_Slowloris, or **high %** in Brute_Force_FTP / SSH where the server responds with SYN-ACK before the client immediately aborts.         |
| syn_flag_percentage_in_total                                                 | Small fraction of total flow flags (2 SYN packets across a multi-packet session).                                    | Dominates total flags in short-lived connection floods (DDoS_LOIC_HTTP, Brute_Force_FTP) where flows terminate right after setup.                                                                                         |
| rst_flag_percentage_in_total**,** rst_flag_counts**, &** bwd_rst_flag_counts | Near 0. Normal web/file sessions close gracefully with FIN flags rather than abrupt RST resets.                      | High spikes in Brute_Force_FTP and Brute_Force_SSH (target server rejects invalid passwords and sends backward RST packets) and DoS_Slowloris (server forcefully kills stalled sockets).                                  |
| fin_flag_percentage_in_total                                                 | Moderate (2 FIN packets at the end of a long browsing or download session).                                          | Elevated in DoS_HULK and Brute_Force_FTP where automated scripts rapidly tear down each HTTP/FTP connection immediately after sending one request.                                                                        |
| psh_flag_percentage_in_total                                                 | Moderate (triggered only when application buffers flush user requests).                                              | High % in DoS_Golden_Eye and DoS_HULK because HTTP flood tools set the PSH flag on every packet to force immediate web-server thread processing.                                                                          |

**C. Packet, Payload & Header Delta-Length (DL) Attributes**

| **Selected Attribute**                                              | **Benign Record Behavior**                                                                                            | **Malicious Record Behavior & Which Attack Shows It**                                                                                                                                                   |
|---------------------------------------------------------------------|-----------------------------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| std_fwd_packets_delta_len **&** fwd_pckts_size_dl_var               | High & irregular (\> 0). Human browsing mixes small ACKs, medium requests, and varied form submissions.               | Collapses to 0 (or near 0) in scripted floods (DDoS_HOIC, DDoS_LOIC_HTTP, Brute_Force_FTP) because automated tools fire identical-length packets in a loop.                                             |
| mean_fwd_packets_delta_len                                          | Smooths out near 0 over long bidirectional sessions as sizes fluctuate up and down.                                   | Shifted away from 0 in DoS_HULK due to continuous asymmetric packet-size jumps across randomized HTTP GET requests.                                                                                     |
| std_fwd_payload_bytes_delta_len                                     | Moderate variance reflecting natural differences between consecutive user HTTP requests.                              | Splits HTTP floods into two groups: \> 0 (high variance) in DoS_HULK (randomizes URL parameters on every request to bypass cache) vs. ≈ 0 (zero change) in DDoS_LOIC_HTTP (replays one static payload). |
| mode_bwd_header_bytes_delta_len**,** \_var**,** \_mean**, &** \_std | 0 variance / uniform headers. Standard servers use fixed 20-byte or 32-byte TCP headers throughout a normal transfer. | Non-zero header Delta-Length shifts in DoS_Slowloris as the server sends TCP window-update and option-header adjustments while waiting on partial HTTP headers.                                         |

**D. TCP Initial Window & Payload Size Attributes**

| **Selected Attribute**   | **Benign Record Behavior**                                                                   | **Malicious Record Behavior & Which Attack Shows It**                                                                                                                                                                                                                                     |
|--------------------------|----------------------------------------------------------------------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| fwd_init_win_bytes       | Median 8192 in our data (the same as DDoS_LOIC_HTTP).                                        | In our data DoS_Slowloris, DoS_SlowHTTP, Brute_Force_FTP and DoS_Golden_Eye share the median 26883; DDoS_HOIC uses 65535, DoS_HULK 219, Bot 256, Brute_Force_SSH 211. These fixed values come from the lab attack machines, so the feature may not generalize: train with and without it. |
| fwd_payload_bytes_mean   | Moderate average payload (hundreds of bytes per HTTP request or upload chunk).               | Extreme contrast: Tiny (1–20 bytes) in DoS_SlowHTTP and Bot C2 heartbeats, vs. large uniform blocks in DDoS_LOIC_HTTP.                                                                                                                                                                    |
| fwd_payload_bytes_std    | High spread across handshakes (0 bytes), ACKs (0 bytes), and data requests (300–1400 bytes). | ≈ 0 (robotic uniformity) in DDoS_LOIC_HTTP and Bot, vs. elevated spread in DoS_Golden_Eye (randomized HTTP Keep-Alive headers).                                                                                                                                                           |
| fwd_payload_bytes_median | Typically 0 bytes in interactive browsing (because pure ACK packets outnumber data packets). | Fixed positive median in Brute_Force_SSH where encrypted credential negotiation packets dominate the flow.                                                                                                                                                                                |

**E. Transmission Rates, Volume & Bulk Attributes**

| **Selected Attribute**                      | **Benign Record Behavior**                                                                            | **Malicious Record Behavior & Which Attack Shows It**                                                                                                                                                                                      |
|---------------------------------------------|-------------------------------------------------------------------------------------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| packets_rate **&** fwd_packets_rate         | Low: median packets_rate 0.40 in our data.                                                            | Highest in the tiny 2-packet flows (Brute_Force_FTP and DoS_SlowHTTP, medians about 10^6) and about 100 in Bot and Brute_Force_SSH. The HTTP floods are close to Benign (HOIC 1.19, HULK 2.29, LOIC 0.41); DoS_Slowloris is lowest (0.17). |
| bytes_rate                                  | Moderate throughput matching normal web page loads or media streaming.                                | Not yet measured per class (to do in Phase 4b). DoS_SlowHTTP flows carry 0 payload bytes (median).                                                                                                                                         |
| down_up_rate                                | Balanced or download-heavy (\>= 1.0). Users send small requests and download larger server responses. | Not yet measured per class (to do in Phase 4b). The expected collapse toward 0 for DDoS_HOIC and DDoS_LOIC_HTTP must be checked against the data.                                                                                          |
| packets_count **&** bwd_packets_count       | Variable packet counts proportional to page/file size, with healthy bwd_packets_count.                | Median packets_count is 2 for Bot, Brute_Force_SSH, Brute_Force_FTP and DoS_SlowHTTP; 9–10 for Benign, HOIC, HULK, LOIC and GoldenEye; 17 for DoS_Slowloris. bwd_packets_count is not yet measured per class.                              |
| subflow_fwd_packets                         | Multiple small subflows as users click links over time.                                               | Single continuous forward subflow in DoS_SlowHTTP that keeps transmitting just fast enough (\< 1s gaps or slow drip) to avoid subflow reset.                                                                                               |
| fwd_bulk_total_size **&** avg_fwd_bulk_rate | Small, intermittent bulk bursts when uploading a file or form.                                        | Massive sustained forward bulk transfers at extreme avg_fwd_bulk_rate in DDoS_HOIC (multi-threaded HTTP booster bursts).                                                                                                                   |

**F. Timing, Inter-Arrival Time (IAT), Active & Idle Attributes**

| **Selected Attribute**                                                    | **Benign Record Behavior**                                                                 | **Malicious Record Behavior & Which Attack Shows It**                                                                                                                         |
|---------------------------------------------------------------------------|--------------------------------------------------------------------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| duration                                                                  | Moderate session length (a few seconds for web requests, bounded by normal user activity). | Very short in Bot, Brute_Force_SSH, Brute_Force_FTP, DoS_SlowHTTP and DDoS_HOIC (median 0.002 s or less); long in DoS_Slowloris (107 s) and DDoS_LOIC_HTTP (22 s).            |
| packet_IAT_std **&** packets_IAT_cov                                      | High (\> 0). Human behavior creates irregular, unpredictable intervals between packets.    | Collapses toward 0 (robotic regularity) in Bot (Zeus/Ares C2 heartbeats firing on a strict timer)—the \#1 way to catch Bot traffic that otherwise looks Benign.               |
| fwd_packets_IAT_max                                                       | Moderate pause between consecutive user clicks.                                            | Expected to be high where connections stall (DoS_Slowloris). Not expected for DoS_SlowHTTP, whose flows have only 2 packets in this dataset. To be measured in Phase 4b.      |
| std_fwd_packets_delta_time**,** \_mean**, &** mean_bwd_packets_delta_time | Irregular forward spacing paired with fast, consistent server response times.              | std_fwd_packets_delta_time ≈ 0 in periodic Bot scripts; mean_bwd_packets_delta_time spikes in DoS_Golden_Eye as the web server slows down under Keep-Alive worker exhaustion. |
| active_mean                                                               | Short bursts of active packet transfer while a page loads.                                 | Prolonged active_mean in DoS_Golden_Eye as persistent Keep-Alive HTTP requests force the server thread to stay continuously busy.                                             |
| idle_mean **&** idle_max                                                  | Moderate idle pauses when a user reads a page on an open tab.                              | Expected to be high in DoS_Slowloris (long, slow flows). Not expected for DoS_SlowHTTP (microsecond flows in this dataset). To be measured in Phase 4b.                       |

## 4. Deep-Dive: How Each of the 10 Classes Is Identified (With Dataset Examples & Attribute Roles)

Below is the behavioral breakdown for all 10 classes in the cleaned BCCC-CSE-CIC-IDS2018 dataset: how each attribute operates, how they combine into a decision path, and the measured EDA medians for each class.

### 1. Benign (Normal Traffic — ~39.2M cleaned rows)

- **Key Columns:** bwd_ack_flag_percentage_in_total, fwd_ack_flag_percentage_in_total, down_up_rate, packet_IAT_std, active_mean, idle_mean, incomplete_handshake (0 in ~63% of flows), std_fwd_packets_delta_len
- **How Each Attribute Plays a Role:**
  - incomplete_handshake & fwd_ack_flag_percentage_in_total / bwd_ack_flag_percentage_in_total: Confirms that the client and server completed a valid TCP 3-way handshake (SYN → SYN-ACK → ACK) and exchanged steady ACK packets in both directions as web pages, DNS queries, or files were acknowledged.
  - down_up_rate: Measures the ratio of downloaded bytes/packets to uploaded bytes/packets; normal interactive sessions stay balanced (typically near 0.5–3.0) rather than collapsing to 0.
  - packet_IAT_std & std_fwd_packets_delta_len: Captures natural human randomness—when a person clicks links, scrolls, or downloads mixed assets (HTML, CSS, images), packet inter-arrival times (packet_IAT_std \> 0) and consecutive packet sizes (std_fwd_packets_delta_len \> 0) fluctuate unpredictably.
  - active_mean & idle_mean: Separates active page-loading bursts from natural user reading pauses without holding connections open indefinitely.
- Measured EDA medians — Benign: duration 0.75 s, packets_count 10, total_payload_bytes 649, packets_rate 0.40, fwd_init_win_bytes 8192; incomplete_handshake = 1 in 37.1% of flows. (Earlier hypothetical example removed: it was not taken from the dataset.)

### 2. DDoS_HOIC (High Orbit Ion Cannon — 2,164,586 rows)

- **Key Columns:** packets_rate, fwd_packets_rate, std_fwd_packets_delta_len, fwd_bulk_total_size, avg_fwd_bulk_rate, down_up_rate, incomplete_handshake (~50%)
- **How Each Attribute Plays a Role:**
  - packets_rate & fwd_packets_rate: HOIC sends many HTTP requests, but in our data its median packets_rate (1.19) is close to Benign (0.40), so rate alone does not separate it; check fwd_packets_rate in Phase 4b.
  - fwd_bulk_total_size & avg_fwd_bulk_rate: Because NTLFlowLyzer groups ≥ 5 consecutive packets sent within 1 second into a "bulk" transfer, HOIC's continuous HTTP blast triggers massive sustained forward bulk sizes and rates.
  - std_fwd_packets_delta_len: Measures the standard deviation of size differences between consecutive forward packets (Packet[i+1] − Packet[i]); HOIC booster scripts fire repetitive HTTP templates of almost identical byte length, driving std_fwd_packets_delta_len toward 0.
  - down_up_rate & incomplete_handshake: As the victim web server's socket queue saturates, it stops replying (down_up_rate → 0) and roughly half of incoming SYN attempts fail to finish handshakes (incomplete_handshake = 1).
- Measured EDA medians — DDoS_HOIC: duration 0.0017 s, packets_count 9, total_payload_bytes 1,008, packets_rate 1.19, fwd_init_win_bytes 65535; incomplete_handshake = 1 in 50.0% of flows. (Earlier hypothetical example removed: it was not taken from the dataset.)

### 3. DoS_HULK (HTTP Unbearable Load King — 1,824,450 rows)

- **Key Columns:** packets_rate, fwd_packets_rate, bytes_rate, std_fwd_payload_bytes_delta_len, mean_fwd_packets_delta_len, fin_flag_percentage_in_total, psh_flag_percentage_in_total, incomplete_handshake (~1.25%)
- **How Each Attribute Plays a Role:**
  - incomplete_handshake & psh_flag_percentage_in_total: Unlike raw SYN floods, HULK completes full TCP connections (incomplete_handshake = 0 in 98.75% of flows) and immediately pushes (PSH) full HTTP GET requests so the web server's application layer is forced to process every query.
  - packets_rate, fwd_packets_rate, & bytes_rate: Captures the high-speed volumetric intensity of HULK's rapid HTTP request loop.
  - std_fwd_payload_bytes_delta_len & mean_fwd_packets_delta_len: HULK evades web caches and WAF rules by dynamically randomizing URL query strings and User-Agent headers on every single request—causing consecutive HTTP payloads to change length (std_fwd_payload_bytes_delta_len \> 0), which cleanly separates HULK from static floods like HOIC and LOIC.
  - fin_flag_percentage_in_total: HULK rapidly closes each connection with a FIN packet right after sending the GET request so it can open a fresh socket immediately.
- Measured EDA medians — DoS_HULK: duration 4.44 s, packets_count 10, total_payload_bytes 1,286, packets_rate 2.29, fwd_init_win_bytes 219; incomplete_handshake = 1 in 1.17% of flows. (Earlier hypothetical example removed: it was not taken from the dataset.)

### 4. DDoS_LOIC_HTTP (Low Orbit Ion Cannon — 289,527 rows)

- **Key Columns:** packets_rate, fwd_packets_rate, duration, fwd_payload_bytes_std, std_fwd_payload_bytes_delta_len, syn_flag_percentage_in_total, bwd_packets_count, incomplete_handshake (~0.14%)
- **How Each Attribute Plays a Role:**
  - incomplete_handshake & syn_flag_percentage_in_total: LOIC-HTTP establishes full TCP sockets (incomplete_handshake = 0 in 99.93% of flows) across rapid short connections, keeping syn_flag_percentage_in_total elevated relative to short packet counts.
  - fwd_payload_bytes_std & std_fwd_payload_bytes_delta_len: LOIC blasts a single hardcoded, static HTTP message repeatedly without randomization—so both overall payload standard deviation (fwd_payload_bytes_std ≈ 0) and packet-to-packet payload Delta-Length (std_fwd_payload_bytes_delta_len ≈ 0) collapse to zero, separating it from DoS_HULK.
  - packets_rate, fwd_packets_rate, duration, & bwd_packets_count: Captures short-duration (duration \< 0.1s), high-rate request bursts where bwd_packets_count drops as the server stops keeping up.
- Measured EDA medians — DDoS_LOIC_HTTP: duration 22.2 s, packets_count 9, total_payload_bytes 984, packets_rate 0.41, fwd_init_win_bytes 8192 (same as Benign); incomplete_handshake = 1 in 0.07% of flows. (Earlier hypothetical example removed: it was not taken from the dataset.)

### 5. Bot (Zeus / Ares Botnet C2 Traffic — 286,092 rows)

- **Key Columns:** packet_IAT_std, packets_IAT_cov, std_fwd_packets_delta_time, bwd_ack_flag_percentage_in_total, fwd_payload_bytes_mean, fwd_payload_bytes_std, fwd_syn_flag_counts, incomplete_handshake (~48.7%)
- **How Each Attribute Plays a Role:**
  - bwd_ack_flag_percentage_in_total & fwd_syn_flag_counts: As shown in Figure 4 and Figure 5 of Shafi et al. (2025), infected bots establish legitimate TCP sessions with their Command-and-Control (C2) server (fwd_syn_flag_counts = 1), making their bwd_ack_flag_percentage_in_total distribution look nearly identical to Benign traffic.
  - packet_IAT_std, packets_IAT_cov, & std_fwd_packets_delta_time: Because bwd_ack_flag_percentage_in_total overlaps with Benign, timing features expose the bot—automated C2 "heartbeat" check-ins execute on a strict software sleep loop (e.g., every 1.00s or 5.00s), driving inter-arrival standard deviation (packet_IAT_std) and coefficient of variation (packets_IAT_cov) near zero.
  - fwd_payload_bytes_mean & fwd_payload_bytes_std: Bots transmit compact, structured status beacons of nearly uniform byte size (fwd_payload_bytes_std ≈ 0) rather than variable web browsing requests.
- Measured EDA medians — Bot: duration 0.00045 s, packets_count 2, total_payload_bytes 0, packets_rate 104.4, fwd_init_win_bytes 256; incomplete_handshake = 1 in 50.0% of flows. (Earlier hypothetical example removed: it was not taken from the dataset.)

### 6. Brute_Force_FTP (Automated FTP Credential Guessing — 193,360 rows)

- **Key Columns:** incomplete_handshake (100%), bwd_syn_flag_counts, fwd_syn_flag_counts, rst_flag_percentage_in_total, fin_flag_percentage_in_total, std_fwd_packets_delta_len, bwd_rst_flag_counts
- **How Each Attribute Plays a Role:**
  - incomplete_handshake & bwd_syn_flag_counts / fwd_syn_flag_counts: Even without using dst_port = 21, 100% of Brute_Force_FTP flows exhibit incomplete_handshake = 1 because automated credential-stuffing scripts open rapid-fire TCP sessions and abort/reset mid-negotiation.
  - std_fwd_packets_delta_len: FTP login attempts send sequential cleartext USER \<name\> and PASS \<word\> commands of nearly fixed dictionary length, keeping forward packet-size Delta-Length variance (std_fwd_packets_delta_len) near zero.
  - rst_flag_percentage_in_total, bwd_rst_flag_counts, & fin_flag_percentage_in_total: When the FTP daemon rejects invalid credentials (FTP 530 Login incorrect), the server or script immediately terminates the session with RST and FIN packets.
- Measured EDA medians — Brute_Force_FTP: duration 0.0000019 s, packets_count 2, total_payload_bytes 0, packets_rate 1,048,576, fwd_init_win_bytes 26883; incomplete_handshake = 1 in 100% of flows. (Earlier hypothetical example removed: it was not taken from the dataset.)

### 7. Brute_Force_SSH (Automated SSH Login Guessing — 188,229 rows)

- **Key Columns:** handshake_duration, incomplete_handshake (~49.9%), bwd_syn_flag_counts, fwd_payload_bytes_median, bwd_rst_flag_counts, rst_flag_percentage_in_total, packets_count
- **How Each Attribute Plays a Role:**
  - handshake_duration & packets_count: Unlike cleartext FTP, every SSH login attempt must perform cryptographic protocol banner exchange and Diffie-Hellman key exchange before password authentication—producing a consistent, non-zero handshake_duration and a fixed packets_count per attempt.
  - fwd_payload_bytes_median: Encrypted SSH key-exchange and authentication blocks are padded to fixed cryptographic block sizes, anchoring fwd_payload_bytes_median at a uniform value.
  - bwd_rst_flag_counts, rst_flag_percentage_in_total, & incomplete_handshake: Repeated failed password attempts cause the SSH daemon (sshd) to drop the channel via RST packets (bwd_rst_flag_counts \>= 1) after max authentication retries.
- Measured EDA medians — Brute_Force_SSH: duration 0.00027 s, packets_count 2, total_payload_bytes 0, packets_rate 100.9, fwd_init_win_bytes 211; incomplete_handshake = 1 in 50.0% of flows. (Earlier hypothetical example removed: it was not taken from the dataset.)

### 8. DoS_SlowHTTP (SlowHTTPTest — 105,550 rows)

- **Key Columns:** incomplete_handshake (100%), duration, idle_mean, idle_max, fwd_packets_IAT_max, bytes_rate, fwd_payload_bytes_mean, subflow_fwd_packets
- **How Each Attribute Plays a Role:**
  - duration, idle_mean, idle_max & fwd_packets_IAT_max: The SlowHTTPTest tool is designed to stall connections, but in this dataset its flows are tiny (median 2 packets, about 3 microseconds). These features are therefore near zero for SlowHTTP; check in Phase 4b whether they help or should be replaced by packets_count and total payload.
  - bytes_rate & fwd_payload_bytes_mean: Because the attacker drips only 1 byte or a tiny fragment every few seconds, bytes_rate collapses near 0 bytes/s and fwd_payload_bytes_mean stays tiny despite the long flow duration.
  - subflow_fwd_packets & incomplete_handshake: All DoS_SlowHTTP flows (100%) have an incomplete handshake; with about 2 packets per flow, sub-flow splitting is unlikely to matter. Verify in Phase 4b.
- Measured EDA medians — DoS_SlowHTTP: duration 0.0000029 s, packets_count 2, total_payload_bytes 0, packets_rate 699,051, fwd_init_win_bytes 26883; incomplete_handshake = 1 in 100% of flows. (Earlier hypothetical example removed: it was not taken from the dataset.)

### 9. DoS_Golden_Eye (HTTP Keep-Alive / Cache-Bypass DoS — 29,475 rows)

- **Key Columns:** active_mean, idle_mean, mean_fwd_packets_delta_time, psh_flag_percentage_in_total, fwd_payload_bytes_std, mean_bwd_packets_delta_time, incomplete_handshake (~8.3%)
- **How Each Attribute Plays a Role:**
  - incomplete_handshake & psh_flag_percentage_in_total: GoldenEye completes legitimate TCP 3-way handshakes (incomplete_handshake = 0 in 91.7% of flows) and uses PSH flags (psh_flag_percentage_in_total) to force the web server to immediately parse Connection: keep-alive and Cache-Control: no-cache headers.
  - fwd_payload_bytes_std: GoldenEye randomizes HTTP headers (User-Agent, Accept-Encoding, Referer) on each request to bypass reverse-proxy caches, creating measurable variance in forward payload sizes (fwd_payload_bytes_std \> 0).
  - active_mean, idle_mean, mean_fwd_packets_delta_time, & mean_bwd_packets_delta_time: Unlike volumetric floods that finish in milliseconds, GoldenEye holds sockets active (active_mean) with periodic keep-alive probes (mean_fwd_packets_delta_time) so the server cannot recycle worker threads.
- Measured EDA medians — DoS_Golden_Eye: duration 7.02 s, packets_count 10, total_payload_bytes 1,328, packets_rate 1.13, fwd_init_win_bytes 26883; incomplete_handshake = 1 in 8.9% of flows. (Earlier hypothetical example removed: it was not taken from the dataset.)

### 10. DoS_Slowloris (Partial HTTP Header Drip Attack — 8,263 rows)

- **Key Columns:** fwd_init_win_bytes, mode_bwd_header_bytes_delta_len, mean_bwd_header_bytes_delta_len, std_bwd_header_bytes_delta_len, bwd_syn_flag_percentage_in_total, bwd_ack_flag_percentage_in_total, rst_flag_counts, incomplete_handshake (~39.4%)
- **How Each Attribute Plays a Role:**
  - bwd_ack_flag_percentage_in_total & bwd_syn_flag_percentage_in_total: As demonstrated in Section 6.1 and Section 6.6 of Shafi et al. (2025), Slowloris opens hundreds of parallel connections (bwd_syn_flag_percentage_in_total elevated) and sends partial HTTP header lines (X-a: b\r\n) without ever sending the final blank \r\n line—so the server never sends HTTP response acknowledgments, driving bwd_ack_flag_percentage_in_total near zero.
  - mode_bwd_header_bytes_delta_len, mean_bwd_header_bytes_delta_len, & std_bwd_header_bytes_delta_len: Reported among the top 10 features by Information Gain in Table 8 of the paper \[not yet verified\]—dripping tiny partial header fragments causes consecutive TCP header lengths (including TCP options/window updates) to shift in distinct, recognizable Delta-Length steps (std_bwd_header_bytes_delta_len \> 0).
  - fwd_init_win_bytes: Reported as \#1 in Table 8 for Slowloris \[not yet verified in the paper\]. Caution: in our data the Slowloris median window (26883) is the same as DoS_SlowHTTP, Brute_Force_FTP and DoS_Golden_Eye, so it does not single out Slowloris, and the value reflects the lab attack machines rather than the attack. Keep it, but train with and without it.
  - rst_flag_counts & incomplete_handshake: Captures half-open sockets (incomplete_handshake = 1) and periodic RST packets when the web server eventually times out stalled header connections.
- Measured EDA medians — DoS_Slowloris: duration 106.8 s, packets_count 17, total_payload_bytes 2,530, packets_rate 0.17, fwd_init_win_bytes 26883; incomplete_handshake = 1 in 39.4% of flows. (Earlier hypothetical example removed: it was not taken from the dataset.)

## 5. Revision Notes (Dec 10, 2026)

- R1. 25 feature names were renamed to the real column names in the cleaned dataset (for example pckts_iat_std → packet_IAT_std, ...\_cnt\_%\_in_total → ...\_percentage_in_total). The selected features are the same 42; only their names changed, and the master list was re-sorted.
- R2. Class descriptions for DDoS_HOIC, DoS_HULK, DDoS_LOIC_HTTP and DoS_SlowHTTP were corrected to match our EDA. In this dataset SlowHTTP flows are 2-packet, microsecond-long flows, and the HTTP floods do not have extreme packet rates.
- R3. Every hypothetical "Dataset Flow Example" was replaced with the measured EDA medians of that class (duration, packets_count, total_payload_bytes, packets_rate, fwd_init_win_bytes, incomplete_handshake share).
- R4. Claims about the paper's Information Gain ranking (Table 8) are marked "not yet verified" until checked in the PDF.
- R5. fwd_init_win_bytes is kept but flagged: its values come from the lab attack machines, so models are trained with and without it.
- R6. Statements marked "to be measured in Phase 4b" have no EDA number yet.

## 6. Next Step: Phase 4b (data-driven validation on train)

- Step 1. Drop constant columns (standard deviation = 0) and near-constant columns.
- Step 2. Drop one column of each pair with \|correlation\| \> 0.95 (on a stratified sample of train, about 20k rows per class).
- Step 3. Rank the remaining features by Random Forest importance (multi-class), cross-checked with an ANOVA F-test.
- Step 4. Train one Random Forest per attack (attack vs Benign) and record its top 10 features.
- Step 5. Compare with the 42 domain features: chosen by both = keep; chosen only by the data = add; chosen only by domain with no importance = drop or keep with a stated reason.
- Step 6. Save reports/feature_report.csv (column, status, reason, importance_rank, top_attacks), figures/feature_importance.png and figures/feature_attack_heatmap.png. Run after Round 1 (models on these 42 features); the data-driven set is due Dec 16 and is used in Round 2.
