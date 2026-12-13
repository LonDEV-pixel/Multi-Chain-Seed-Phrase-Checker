
import csv
import time
import requests

from bip_utils import (
    Bip39SeedGenerator,
    Bip39MnemonicValidator,
    Bip44,
    Bip44Coins,
    Bip44Changes
)


# ============================================================
# CONFIGURATION
# ============================================================

INPUT_FILE = "seeds.txt"
CSV_OUTPUT = "scan_results.csv"
FOUND_OUTPUT = "balances_found.txt"
INVALID_OUTPUT = "invalid_seeds.txt"

TIMEOUT = 20
DELAY = 0.3

session = requests.Session()

session.headers.update({
    "User-Agent": "LocalWalletBalanceChecker/1.1"
})


# ============================================================
# NETWORK CONFIGURATION
# ============================================================

NETWORKS = {
    "BTC": {
        "coin": Bip44Coins.BITCOIN,
        "type": "blockstream",
        "url": "https://blockstream.info/api/address/"
    },

    "ETH": {
        "coin": Bip44Coins.ETHEREUM,
        "type": "evm",
        "url": "https://ethereum-rpc.publicnode.com"
    },

    "BNB": {
        "coin": Bip44Coins.ETHEREUM,
        "type": "evm",
        "url": "https://bsc-rpc.publicnode.com"
    },

    "SOL": {
        "coin": Bip44Coins.SOLANA,
        "type": "solana",
        "url": "https://api.mainnet-beta.solana.com"
    },

    "POL": {
        "coin": Bip44Coins.ETHEREUM,
        "type": "evm",
        "url": "https://polygon-bor-rpc.publicnode.com"
    },

    "LTC": {
        "coin": Bip44Coins.LITECOIN,
        "type": "blockcypher",
        "url": "https://api.blockcypher.com/v1/ltc/main/addrs/"
    },

    "DOGE": {
        "coin": Bip44Coins.DOGECOIN,
        "type": "blockcypher",
        "url": "https://api.blockcypher.com/v1/doge/main/addrs/"
    },

    "XRP": {
        "coin": Bip44Coins.RIPPLE,
        "type": "xrp",
        "url": "https://s1.ripple.com:51234/"
    },

    "AVAX": {
        "coin": Bip44Coins.ETHEREUM,
        "type": "evm",
        "url": "https://avalanche-c-chain-rpc.publicnode.com"
    },

    "TRX": {
        "coin": Bip44Coins.TRON,
        "type": "tron",
        "url": "https://api.trongrid.io"
    }
}


# ============================================================
# ADDRESS GENERATION
# ============================================================

def derive_address(seed_bytes, coin):

    wallet = Bip44.FromSeed(seed_bytes, coin)

    account = (
        wallet
        .Purpose()
        .Coin()
        .Account(0)
        .Change(Bip44Changes.CHAIN_EXT)
        .AddressIndex(0)
    )

    return account.PublicKey().ToAddress()


# ============================================================
# HTTP HELPERS
# ============================================================

def get_json(url):

    response = session.get(
        url,
        timeout=TIMEOUT
    )

    response.raise_for_status()

    return response.json()


def post_json(url, payload):

    response = session.post(
        url,
        json=payload,
        timeout=TIMEOUT
    )

    response.raise_for_status()

    return response.json()


# ============================================================
# BITCOIN BALANCE
# ============================================================

def check_bitcoin(address, url):

    data = get_json(url + address)

    chain = data["chain_stats"]

    balance = (
        chain["funded_txo_sum"]
        - chain["spent_txo_sum"]
    )

    return balance / 100_000_000


# ============================================================
# ETHEREUM / EVM BALANCE
# ============================================================

def check_evm(address, url):

    data = post_json(url, {
        "jsonrpc": "2.0",
        "method": "eth_getBalance",
        "params": [address, "latest"],
        "id": 1
    })

    if "error" in data:
        raise RuntimeError(data["error"])

    return int(data["result"], 16) / 10**18


# ============================================================
# LITECOIN / DOGECOIN BALANCE
# ============================================================

def check_blockcypher(address, url):

    data = get_json(url + address)

    return data["balance"] / 100_000_000


# ============================================================
# SOLANA BALANCE
# ============================================================

def check_solana(address, url):

    data = post_json(url, {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "getBalance",
        "params": [address]
    })

    if "error" in data:
        raise RuntimeError(data["error"])

    return data["result"]["value"] / 1_000_000_000


# ============================================================
# XRP BALANCE - FIXED
# ============================================================

def check_xrp(address, url):

    data = post_json(url, {
        "method": "account_info",
        "params": [{
            "account": address,
            "ledger_index": "validated",
            "strict": True
        }]
    })

    # API-level errors
    if "error" in data:

        error = data["error"]

        if error in ("actNotFound", "lgrNotFound"):
            return 0.0

        raise RuntimeError(str(error))

    result = data.get("result", {})

    # Account does not exist
    if result.get("error") == "actNotFound":
        return 0.0

    account_data = result.get("account_data")

    if not account_data:

        raise RuntimeError(
            "Unexpected XRP API response: "
            + str(data)
        )

    drops = account_data.get("Balance")

    if drops is None:
        raise RuntimeError("XRP balance field is missing")

    # 1 XRP = 1,000,000 drops
    return int(drops) / 1_000_000


# ============================================================
# TRON BALANCE
# ============================================================

def check_tron(address, url):

    data = post_json(
        url + "/wallet/getaccount",
        {
            "address": address,
            "visible": True
        }
    )

    return data.get("balance", 0) / 1_000_000


# ============================================================
# BALANCE ROUTER
# ============================================================

def check_balance(symbol, address):

    network = NETWORKS[symbol]

    network_type = network["type"]
    url = network["url"]

    if network_type == "evm":
        return check_evm(address, url)

    elif network_type == "blockstream":
        return check_bitcoin(address, url)

    elif network_type == "blockcypher":
        return check_blockcypher(address, url)

    elif network_type == "solana":
        return check_solana(address, url)

    elif network_type == "xrp":
        return check_xrp(address, url)

    elif network_type == "tron":
        return check_tron(address, url)

    raise ValueError("Unsupported network")


# ============================================================
# SEED PROCESSING
# ============================================================

def process_seed(mnemonic, line_number, csv_writer):

    print("\n" + "=" * 65)
    print(f"SEED ENTRY: {line_number}")
    print("=" * 65)

    try:

        validator = Bip39MnemonicValidator()

        if not validator.IsValid(mnemonic):
            raise ValueError("Invalid BIP39 mnemonic")

        seed_bytes = Bip39SeedGenerator(
            mnemonic
        ).Generate()

    except Exception as error:

        print(f"[INVALID] {error}")

        with open(
            INVALID_OUTPUT,
            "a",
            encoding="utf-8"
        ) as file:

            file.write(
                f"Line {line_number}: Invalid mnemonic\n"
            )

        return

    for symbol, network in NETWORKS.items():

        try:

            address = derive_address(
                seed_bytes,
                network["coin"]
            )

            balance = check_balance(
                symbol,
                address
            )

            status = (
                "BALANCE FOUND"
                if balance > 0
                else "EMPTY"
            )

            print(
                f"[{status}] {symbol}: "
                f"{balance:.12f} | {address}"
            )

            csv_writer.writerow([
                line_number,
                symbol,
                address,
                balance,
                status
            ])

            if balance > 0:

                with open(
                    FOUND_OUTPUT,
                    "a",
                    encoding="utf-8"
                ) as file:

                    file.write(
                        f"Seed entry: {line_number}\n"
                        f"Coin: {symbol}\n"
                        f"Address: {address}\n"
                        f"Balance: {balance:.12f}\n"
                        + "-" * 50 + "\n"
                    )

        except Exception as error:

            print(
                f"[ERROR] {symbol}: {error}"
            )

            csv_writer.writerow([
                line_number,
                symbol,
                "",
                "",
                f"ERROR: {error}"
            ])

        time.sleep(DELAY)


# ============================================================
# MAIN APPLICATION
# ============================================================

def main():

    print("=" * 65)
    print("       MULTI-COIN BIP39 WALLET BALANCE CHECKER")
    print("=" * 65)

    try:

        with open(
            INPUT_FILE,
            "r",
            encoding="utf-8"
        ) as file:

            seeds = [
                line.strip()
                for line in file
                if line.strip()
            ]

    except FileNotFoundError:

        print("[ERROR] seeds.txt was not found!")
        return

    if not seeds:

        print("[ERROR] No seed phrases found!")
        return

    print(f"\nLoaded seed entries: {len(seeds)}")
    print(f"Supported networks: {len(NETWORKS)}")
    print("\nStarting scan...\n")

    total = len(seeds)

    with open(
        CSV_OUTPUT,
        "w",
        newline="",
        encoding="utf-8"
    ) as csv_file:

        writer = csv.writer(csv_file)

        writer.writerow([
            "Seed Entry",
            "Coin",
            "Address",
            "Balance",
            "Status"
        ])

        for index, mnemonic in enumerate(
            seeds,
            start=1
        ):

            print(
                f"\nProgress: {index}/{total}"
            )

            process_seed(
                mnemonic,
                index,
                writer
            )

            csv_file.flush()

    print("\n" + "=" * 65)
    print("SCAN COMPLETED")
    print("=" * 65)

    print(f"Total seed entries: {total}")
    print(f"Results: {CSV_OUTPUT}")
    print(f"Positive balances: {FOUND_OUTPUT}")
    print(f"Invalid phrases: {INVALID_OUTPUT}")


if __name__ == "__main__":
    main()
