![Windows Compatibility](https://img.shields.io/badge/Windows-10%2C%2011-blue)
![Downloads](https://img.shields.io/github/downloads/LonDEV-pixel/Multi-Chain-Seed-Phrase-Checker/total)

# BIP39 Seed Phrase Checker

**Multi Chain Seed Phrase Checker** is a desktop application developed for Windows. It offers the option to scan your BIP39-format "seed phrases" (recovery phrases) for balances across 10 different blockchain networks (BTC, ETH, BNB, SOL, POL, LTC, DOGE, XRP, AVAX, TRX).

Built by Python.


## Getting started

There are two ways to use Multi Chain Seed Phrase Checker:

### Option A — Download a release (highly recommended) ✅

Grab the latest build from the [Releases page](https://github.com/LonDEV-pixel/Multi-Chain-Seed-Phrase-Checker/releases). No Python installation needed. Just run the Seed Phrase Checker.exe

### Option B — Run from source

Requires **Python 3.10+** on **Windows 10/11**. Dependencies (installed from `requirements.txt`)

```powershell
pip install -r  requirements.txt
python main.py
```

## How to use

1. Create a file named seeds.txt and add to it the seed phrases for which you want to check the balance. If you don't have any seed phrases, you can use this seed phrase generator: [Seed Phrase Generator](https://github.com/LonDEV-pixel/BIP39-Seed-Phrase-Generator)
2. Launch the application
3. Once the scan is complete, check the scan_results.csv file. You will see the Seed Entry, Coin, Address, Balance, and Status values ​​for all the seed phrases.


## Features

- An executable (exe) build that works without requiring any coding knowledge or the installation of Python.
- It uses public APIs, so you don't need to change anything. The EXE file also contains backup APIs.
- Blockchain networks to scan:
1. Bitcoin (BTC)
2. Ethereum (ETH)
3. BNB Smart Chain (BNB)
4. Solana (SOL)
5.Polygon (POL)
6. Litecoin (LTC)
7. Dogecoin (DOGE)
8. XRP (Ripple)
9. Avalanche C-Chain (AVAX)
10. Tron (TRX)

## Downloads

Latest public builds are on the [Releases page](https://github.com/LonDEV-pixel/Multi-Chain-Seed-Phrase-Checker/releases).

# ![Seed Phrase Checker](https://raw.githubusercontent.com/LonDEV-pixel/Multi-Chain-Seed-Phrase-Checker/refs/heads/main/Seed%20Phrase%20Balance%20Checker.png)
