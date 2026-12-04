# ParamRisk: Parametric Climate Risk & Pricing Engine

[![Python Version](https://img.shields.io/badge/Python-3.9%20%7C%203.10%20%7C%203.11%20%7C%203.12-blue)](https://www.python.org/)
[![Build Status](https://img.shields.io/badge/Tests-8%20Passed-emerald)](tests/)
[![Domain](https://img.shields.io/badge/Domain-Climate%20Insurtech%20%26%20Parametric%20Risk-purple)](https://github.com/nilesh7757/paramRisk)
[![License](https://img.shields.io/badge/License-MIT-slate)](LICENSE)

ParamRisk is a Python pricing tool for **parametric weather insurance**. I built it to model drought and heatwave risks across four districts in Gujarat (Rajkot, Porbandar, Junagadh, and Ahmedabad) using 31 years of real weather records.

The core pricing engine runs in standard Python with no external libraries required.

---

## Why Parametric Insurance?

Traditional insurance is slow. When a farmer loses a crop, an inspector has to visit the field, check the damage, and file paperwork. Payouts often take months.

**Parametric insurance works differently:**
- You agree on a clear weather trigger up front, like rainfall dropping below `140 mm` or summer heat crossing `44.0°C`.
- When real satellite or weather station data crosses that line, the payout fires automatically within days.
- There are no field surveys, no claim disputes, and fast cash when people need it most.

---

## How It Works

```
[ Real ERA5 Weather Data (1995-2025) ]
                  |
                  v
[ Gumbel Extreme Value Fitting (Method of Moments) ]
                  |
                  v
[ Return Period Table (1-in-10, 1-in-50 year events) ]
                  |
                  v
[ Contract Setup (Strike & Exit Thresholds) ]
                  |
                  v
[ 10,000 Monte Carlo Simulations ]
                  |
                  v
[ Pure Premium, VaR 95%, VaR 99%, Tail VaR 99%, Retail Price ]
```

### 1. Real Weather Data (`data/fetch_real_era5_data.py`)
`data/historical_climate_data.csv` holds **124 annual records (1995–2025)** pulled from the Open-Meteo ERA5 weather archive for **Rajkot, Porbandar, Junagadh, and Ahmedabad**. For each year and district, it tracks:
- Total monsoon sowing rainfall (June–July)
- Longest dry spell (`< 2.5 mm` rain per day) during sowing
- Peak summer temperature (March–June)

### 2. Extreme Value Theory (`engine/extreme_value.py`)
A normal bell curve assumes extreme heatwaves or droughts almost never happen, so it prices disaster risk too low. ParamRisk uses a **Gumbel distribution** instead, fitted with **Method of Moments**:

$$\beta = \frac{s \sqrt{6}}{\pi}, \qquad \mu = \bar{x} - \gamma \beta \quad (\gamma \approx 0.5772)$$

From $\mu$ and $\beta$, the engine calculates return periods ($T = 2, 5, 10, 25, 50, 100$ years):

$$x_T = \mu - \beta \ln\left(-\ln\left(1 - \frac{1}{T}\right)\right)$$

### 3. Contract Payout Rules (`engine/parametric_contract.py`)
Each policy has two thresholds:
- **Strike ($T_{\text{strike}}$)**: where payouts begin.
- **Exit ($T_{\text{exit}}$)**: where the payout hits 100% of the limit (so the insurer's risk stays capped).

Between Strike and Exit, the payout grows in a straight line. The contract class supports both **deficit** triggers (drought) and **excess** triggers (heatwaves).

### 4. Monte Carlo Simulation (`engine/monte_carlo.py`)
31 years of history is too short to see rare 1-in-50 or 1-in-100 year disasters. Using **Inverse Transform Sampling** ($x = \mu - \beta \ln(-\ln u)$), the engine simulates **10,000 synthetic seasons** and reports:
- **Pure Premium**: average payout across all 10,000 simulated years.
- **Burn Rate**: Pure Premium divided by the maximum payout.
- **VaR 95% and VaR 99%**: the cutoff where 95% (or 99%) of years stay below that loss.
- **Tail VaR 99%**: the average loss inside the worst 1% of years.
- **Commercial Premium**: Pure Premium plus a 15% volatility buffer (of standard deviation) and 10% operating expenses.

---

## Areas Covered

| Area | File | What It Does |
| :--- | :--- | :--- |
| **Data Pipeline** | `data/fetch_real_era5_data.py` | Downloads real 1995–2025 ERA5 daily weather for 4 Gujarat districts. |
| **Statistics / EVT** | `engine/extreme_value.py` | Fits Gumbel parameters and builds return period tables. |
| **Product Design** | `engine/parametric_contract.py` | Models drought (`DEFICIT`) and heatwave (`EXCESS`) payout curves. |
| **Risk Pricing** | `engine/monte_carlo.py` | Runs 10,000 simulations to compute Pure Premium, VaR, and Tail VaR. |
| **Testing** | `tests/test_engine.py` | 8 unit tests checking math bounds, payouts, and simulation metrics. |
| **Dashboards** | `app.py`, `dashboard.html` | Interactive Streamlit app and standalone browser dashboard. |

---

## Quickstart

### 1. Clone the Repo
```bash
git clone https://github.com/nilesh7757/paramRisk.git
cd paramRisk
```

### 2. Run the Tests (8/8 Pass)
```bash
python3 -m unittest discover -s tests -p "test_*.py"
```

### 3. Run the Pricing Pipeline
```bash
python3 main.py
```

### 4. Refresh Real ERA5 Weather Data (Optional)
```bash
python3 data/fetch_real_era5_data.py
```

### 5. Open the Dashboard
- **In any browser**: open `dashboard.html` directly.
- **With Streamlit**:
  ```bash
  pip install streamlit
  streamlit run app.py
  ```

---

## Sample Output (10,000 Runs on Real 1995–2025 ERA5 Data)

```text
==============================================================================
  STEP 1: EXTREME VALUE THEORY (EVT) PARAMETER ESTIMATION
==============================================================================
• Saurashtra Rainfall Deficit Gumbel Parameters:
  Location (mu): 43.74 mm | Scale (beta): 73.57 mm
• Ahmedabad Max Summer Temperature Gumbel Parameters:
  Location (mu): 42.72 °C | Scale (beta): 0.99 °C

==============================================================================
  STEP 2: ACTUARIAL CLIMATE RETURN PERIOD TABLE (AHMEDABAD HEATWAVE)
==============================================================================
Return Period (Years)    | Exceedance Prob    | Design Max Temp (°C)  
------------------------------------------------------------------------
2                        | 0.5000             | 43.08                 
5                        | 0.2000             | 44.21                 
10                       | 0.1000             | 44.95                 
25                       | 0.0400             | 45.89                 
50                       | 0.0200             | 46.59                 
100                      | 0.0100             | 47.28                 

==============================================================================
  STEP 4: MONTE CARLO ACTUARIAL PRICING (10,000 STOCHASTIC ITERATIONS)
==============================================================================
Contract Evaluated: Ahmedabad Urban Daily-Wage Heatwave Shield
• Total Iterations       : 10,000
• Trigger Claim Frequency: 23.73% of seasons
• Pure Premium (Expected): ₹1,050.78 (7.01% Burn Rate)
• Standard Deviation     : ₹2,694.46
• Value-at-Risk (VaR 95%): ₹7,238.93
• Value-at-Risk (VaR 99%): ₹14,179.93
• Tail VaR (Expected 99%): ₹14,923.36
• Suggested Commercial   : ₹1,560.03 (Includes 15% Risk Margin + 10% OpEx)
```

---

## Project Structure

```
paramRisk/
├── engine/
│   ├── __init__.py
│   ├── extreme_value.py        # Gumbel fitting and return periods
│   ├── parametric_contract.py  # Strike/exit linear payout logic
│   └── monte_carlo.py          # 10,000-run simulation and VaR / TVaR
├── data/
│   ├── fetch_real_era5_data.py      # Fetches 1995-2025 ERA5 data from Open-Meteo
│   ├── historical_climate_data.csv  # 124 real annual records (4 Gujarat districts)
│   └── generate_sample_data.py      # Offline fallback generator
├── tests/
│   └── test_engine.py          # 8 unit tests
├── app.py                      # Streamlit web app
├── dashboard.html              # Browser dashboard
├── main.py                     # Main CLI script
├── output_actuarial_report.json # Saved pricing output
├── requirements.txt
└── README.md
```

---

## Author
- **Nilesh Mori** — B.Tech (Hons.) in ICT with Minor in Computational Science, DA-IICT (2023–2027)
- [GitHub](https://github.com/nilesh7757) • [LeetCode (1831 Knight)](https://leetcode.com/nileshmori7757/) • [LinkedIn](https://www.linkedin.com/in/nileshmori7757/)

Licensed under the [MIT License](LICENSE).
