# Packet loss attribution in an indoor LoRaWAN deployment

[![Dataset](https://img.shields.io/badge/dataset-Zenodo-1682D4?logo=zenodo&logoColor=white)](https://doi.org/10.5281/zenodo.15349730)
[![Data paper](https://img.shields.io/badge/data%20paper-IEEE%20Access-00629B?logo=ieee&logoColor=white)](https://doi.org/10.1109/ACCESS.2025.3569164)
[![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![License](https://img.shields.io/badge/license-MIT-3DA639)](LICENSE)

[Approach](#approach) · [Findings](#findings) · [Reproduce](#reproduce) · [Notebooks](#notebooks) · [Data](#data) · [Cite and credit](#cite-and-credit)

Where did each send attempt of a year-long indoor LoRaWAN deployment end: refused by the device's modem, lost on a radio link, lost after the gateways, or removed by the data cleaning? Booking all 3,145,617 attempts to one stage each shows why the packet delivery ratio (PDR) of one deployment ranges from 84.57&nbsp;% to 99.972&nbsp;%, depending on what is counted as sent and as delivered.

<p align="center"><img src="Figures/year_by_device_and_day.svg" width="900" alt="Two heat maps over the year, one row per end device and one column per day: the share of attempts that the modem refused, and the share of frames that no gateway stored"></p>

<sub>(a) Attempts that the modem refused, as a share of the device's attempts that day. (b) Frames that no gateway stored, as a share of the frames transmitted that day. Gray: a day of which less than half lies within a session of the device. Days are in UTC. Notebook 07 draws the figure.</sub>

## Approach

Six end devices, ED0 to ED5, on one office floor at the University of Siegen sent a confirmed uplink about once a minute from 1 October 2024 to 30 September 2025, received by the project gateway kerlink001 and by community gateways of The Things Network. The devices cycled through the spreading factors (SF), five attempts at each, from SF12 down to SF7 until 4 July 2025 and from SF7 up to SF10 afterwards. The payload carries the device's count of send attempts *p*, the LoRaWAN header the frame counter *f*. Between two stored frames of a device, Δ*f* − 1 frames were transmitted but not stored, and Δ*p* − Δ*f* attempts sent no frame. The counters and three records of the same uplinks place every loss:

| Compared | Separates |
|---|---|
| attempt counter and frame counter | attempts that the modem refused from frames lost after transmission |
| kerlink001's record and the record of every gateway | frames lost on the link to kerlink001 from frames that no gateway stored |
| silences of at least 4&nbsp;min with no frame from any device | losses after the gateways from losses on the radio links |
| kerlink001's record before and after the data cleaning | frames that the cleaning removed from frames never received |

The numbers describe one floor, six devices and one project gateway over one year.

## Findings

Each send attempt ends in one class ([`03_ledger`](Results/03_ledger.csv)):

| Where the attempt ended | Attempts | % |
|---|---:|---:|
| No frame sent (refused by the modem) | 251,379 | 7.99 |
| Stored via kerlink001, kept by the cleaning | 2,660,268 | 84.57 |
| Stored via kerlink001, removed by the cleaning | 3,358 | 0.11 |
| Stored via community gateways only, kerlink001 silent | 1,304 | 0.04 |
| Stored via community gateways only, lost on the link to kerlink001 | 29,571 | 0.94 |
| Not stored, network silence | 198,974 | 6.33 |
| Not stored, kerlink001 silence | 316 | 0.01 |
| Not stored, lost on every link | 447 | 0.01 |

The PDR depends on what is counted ([`03_pdr_intervals`](Results/03_pdr_intervals.csv)):

| Counted as sent | Counted as delivered | PDR (%) | 95&nbsp;% interval |
|---|---|---:|---|
| every attempt | in the cleaned file | 84.57 | 79.04 to 88.43 |
| every frame transmitted | in the cleaned file | 91.92 | 85.94 to 96.08 |
| frames outside kerlink001's and the network's silences | in the cleaned file | 98.76 | 98.66 to 98.88 |
| frames outside kerlink001's and the network's silences | received by kerlink001 | 98.89 | 98.80 to 98.99 |
| frames outside the network's silences | stored through any gateway | 99.972 | 99.943 to 99.989 |

The 95&nbsp;% intervals come from a moving-block bootstrap over the days, with blocks of 7&nbsp;days drawn within each SF schedule, since losses come in bursts (binomial intervals would span at most ±0.04 points). With silences of 2 to 60&nbsp;min instead of 4&nbsp;min, the last three ratios stay within 98.54 to 98.77&nbsp;%, 98.67 to 98.89&nbsp;% and 99.75 to 99.98&nbsp;% ([`03_threshold_sensitivity`](Results/03_threshold_sensitivity.csv)).

- **Silences.** The network record has 114 silences, 606&nbsp;h in all. A modem refuses new attempts while it retransmits an unacknowledged uplink. During 96.9&nbsp;% of the silent time, the modems refused 9.94&nbsp;% and 0.50&nbsp;% of the attempts under the two SF schedules, against 10.12&nbsp;% and 0.29&nbsp;% in the 24&nbsp;h before and after, which indicates that the network server received and acknowledged the frames that the database lacks ([`06_summary`](Results/06_summary.csv)).
- **Refusals.** Under the first schedule, 10.45&nbsp;% of the attempts sent no frame, and under the second, 0.33&nbsp;%. A model of a duty cycle of 1&nbsp;% per sub-band predicts that the fourth attempt at SF12 and the second at SF11 of the first schedule's cycle send no frame, and each sent a frame only 3 times. It also predicts the spacing of the frames at every position to within 0.18&nbsp;s ([`04_timing`](Results/04_timing.csv)).
- **Acknowledgments.** The network server tries kerlink001 first to acknowledge all but 68 of the 2,663,626 frames that kerlink001 received. On its own concentrator counter, kerlink001 lacks 54.3&nbsp;% [51.4, 56.6] of the frames that overlap the first receive-window slot of such an acknowledgment. It lacks 0.43&nbsp;% [0.41, 0.45] of the frames that overlap neither a slot nor another uplink, and none of the 496 frames under the slots of uplinks that it did not receive. This is consistent with a gateway that cannot receive while it transmits ([`06_intervals`](Results/06_intervals.csv)).
- **Indoor air.** With or without the device, hour, weekday, SF and month held fixed, whether kerlink001 received a frame shows no association with CO<sub>2</sub>, PM<sub>2.5</sub>, temperature or pressure, with odds ratios per interquartile range of 0.96 to 1.04 and every 95&nbsp;% interval including 1 (1,667,948 frames of ED0 to ED4 that a community gateway received). For humidity, the odds ratio of 1.13 [1.03, 1.26] with the device, hour, weekday and SF held fixed becomes 1.16 [0.99, 1.34] once the month is held fixed as well. The cleaning, which screens the sensor readings for outliers, removed 0.37&nbsp;% of the frames in the highest fifth of CO<sub>2</sub> against 0.04&nbsp;% in the lowest ([`05_models`](Results/05_models.csv), [`05_fifths`](Results/05_fifths.csv)).

## Reproduce

```bash
python3.12 -m venv .venv && source .venv/bin/activate
python -m pip install -r requirements.txt
python -m ipykernel install --user --name lorawan-loss-ledger \
    --display-name "Python (LoRaWAN loss ledger)"
bash get_data.sh    # three dataset files, 5.6 GB, into ../all_data_files/
bash run_all.sh     # the seven notebooks in order, in place
```

A fresh clone reproduces every file in `Results/` and `Figures/` byte for byte in about 12&nbsp;min, with a memory peak of 17.5&nbsp;GB (checked on Ubuntu 24.04 with Python 3.12.3). Every random draw comes from a generator with a fixed seed. Notebook 07 needs Arial and Times New Roman, on Ubuntu from `ttf-mscorefonts-installer`. The executed notebooks and the tracked results hold the reported run, so they can be read without running anything.

## Notebooks

| Notebook | Content | Writes |
|---|---|---|
| [`01_Data_and_Counters`](01_Data_and_Counters.ipynb) | frames, sessions and gateways of the raw export, against the two kerlink001 files | `01_*.csv`, the frame table |
| [`02_Reconstruction_and_Silences`](02_Reconstruction_and_Silences.ipynb) | the packet-counter reconstruction on the cleaned file and on three frame records, and the silences | `02_*.csv` |
| [`03_Loss_Ledger`](03_Loss_Ledger.ipynb) | where each attempt ended, the delivery ratios, the pass rates and the availability | `03_*.csv` |
| [`04_Attempts_Without_Frame`](04_Attempts_Without_Frame.ipynb) | the attempts that sent no frame, against the duty cycle | `04_*.csv` |
| [`05_Environment_and_Delivery`](05_Environment_and_Delivery.ipynb) | the five sensor readings against reception, the cleaning and the cleaned file | `05_*.csv` |
| [`06_Acknowledgments_and_Retransmissions`](06_Acknowledgments_and_Retransmissions.ipynb) | kerlink001's misses during acknowledgments, the retransmissions, and the refusals during silences | `06_*.csv` |
| [`07_Figures`](07_Figures.ipynb) | the four figures as PDF, and the year by device and day also as SVG | `07_*.csv`, `Figures/` |

[`loss_ledger.py`](loss_ledger.py) holds the shared code: the data files, the frame table, the reconstruction, the silences and the moving-block bootstrap.

## Data

`get_data.sh` downloads three files of the [Zenodo record](https://doi.org/10.5281/zenodo.15349730) into `../all_data_files/`, beside the repository, drops the number before each name and checks each file's MD5 checksum. A file already there with the right checksum is kept.

| Zenodo file | Version | Size | Holds |
|---|---|---:|---|
| `1.unsorted_combined_measurements_data.csv` | [3](https://doi.org/10.5281/zenodo.23127026) | 2.86&nbsp;GB | every uplink, with the gateways that received it (up to four) |
| `1.combined_measurements_data.csv` | [4](https://doi.org/10.5281/zenodo.23496955) | 2.31&nbsp;GB | kerlink001's uplinks before the sensor cleaning |
| `3.cleaned_dataset_per_device.csv` | [4](https://doi.org/10.5281/zenodo.23496955) | 0.45&nbsp;GB | kerlink001's uplinks after the sensor cleaning |

Notebook 01 writes the frame table, `Data_Files/frames.parquet` (one row per frame, not versioned).

## Cite and credit

- Code: [`CITATION.cff`](CITATION.cff).
- Data: the [dataset](https://doi.org/10.5281/zenodo.15349730) and its data paper, N. M. Obiri and K. Van Laerhoven, "A Comprehensive Data Description for LoRaWAN Path Loss Measurements in an Indoor Office Setting: Effects of Environmental Factors," *IEEE Access*, vol. 13, pp. 83148–83170, 2025, doi:10.1109/ACCESS.2025.3569164.
- Method: the packet-counter reconstruction comes from Vincent Mwenda Mworia's Master's thesis, *Event-Conditioned Reliability Analysis of Indoor LoRaWAN Links Using Packet-Counter Reconstruction* (University of Siegen, 2026, [doi:10.5281/zenodo.24127720](https://doi.org/10.5281/zenodo.24127720)), and from the analysis code that goes with it. This repository rebuilds it on frames, with the record of every gateway, the removals of the cleaning and the timing of the attempts.

## License

The code is under the [MIT License](LICENSE). The dataset is published on Zenodo under CC BY 4.0.
