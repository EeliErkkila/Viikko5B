# Copyright (c) 2025 Eeli Erkkila, Aatu Paasila
# License: MIT

from __future__ import annotations

import csv
from datetime import datetime, date
from typing import List, Dict, Tuple


def lue_data(tiedoston_nimi: str) -> List[Dict[str, object]]:
    """
    Lukee yhden viikon CSV-tiedoston ja palauttaa listan mittauksia.
    Jokainen mittaus sisältää päivän (date), kulutuksen ja tuotannon
    vaiheittain Wh-yksikössä.
    """
    mittaukset: List[Dict[str, object]] = []
    
    with open(tiedoston_nimi, encoding="utf-8") as tiedosto:
       
        lukija = csv.DictReader(tiedosto, delimiter=";")

        for rivi in lukija:
            aika_str = rivi["Aika"]
            aika = datetime.fromisoformat(aika_str)
            paiva = aika.date()

            kulutus_v1 = float(rivi["Kulutus vaihe 1 Wh"])
            kulutus_v2 = float(rivi["Kulutus vaihe 2 Wh"])
            kulutus_v3 = float(rivi["Kulutus vaihe 3 Wh"])

            tuotanto_v1 = float(rivi["Tuotanto vaihe 1 Wh"])
            tuotanto_v2 = float(rivi["Tuotanto vaihe 2 Wh"])
            tuotanto_v3 = float(rivi["Tuotanto vaihe 3 Wh"])

            mittaukset.append(
                {
                "paiva": paiva,
                "kulutus": (kulutus_v1, kulutus_v2, kulutus_v3),
                "tuotanto": (tuotanto_v1, tuotanto_v2, tuotanto_v3),
                }
            )

    return mittaukset


def laske_paivasummat(
    mittaukset: List[Dict[str, object]]
) -> Dict[date, Dict[str, Tuple[float, float, float]]]:
    """
    Laskee päiväkohtaiset kulutus- ja tuotantosummat.
    Palauttaa sanakirjan:
    {päivä: {"kulutus": (kWh_v1, kWh_v2, kWh_v3),
    "tuotanto": (kWh_v1, kWh_v2, kWh_v3)}}
    """
    paiva_summat_wh: Dict[date, Dict[str, List[float]]] = {}

    for mittaus in mittaukset:
        paiva = mittaus["paiva"]
        kulutus_wh = mittaus["kulutus"]
        tuotanto_wh = mittaus["tuotanto"]

        if paiva not in paiva_summat_wh:
            paiva_summat_wh[paiva] = {
                "kulutus_wh": [0.0, 0.0, 0.0],
                "tuotanto_wh": [0.0, 0.0, 0.0],
            }

        
        for i in range(3):
            paiva_summat_wh[paiva]["kulutus_wh"][i] += kulutus_wh[i]
            paiva_summat_wh[paiva]["tuotanto_wh"][i] += tuotanto_wh[i]

   
    paiva_summat_kwh: Dict[date, Dict[str, Tuple[float, float, float]]] = {}

    for paiva, arvot in paiva_summat_wh.items():
        kulutus_kwh = tuple(x / 1000.0 for x in arvot["kulutus_wh"])
        tuotanto_kwh = tuple(x / 1000.0 for x in arvot["tuotanto_wh"])
        paiva_summat_kwh[paiva] = {
            "kulutus": kulutus_kwh,
            "tuotanto": tuotanto_kwh,
        }

    return paiva_summat_kwh


def muotoile_pvm(paiva: date) -> str:
    """
    Muodostaa päivämäärän suomalaisessa muodossa pv.kk.vvvv.
    Esimerkiksi 13.10.2025.
    """
    return f"{paiva.day}.{paiva.month}.{paiva.year}"


def muotoile_kwh(arvo: float) -> str:
    """
    Muodostaa kWh-arvon kahden desimaalin tarkkuudella,
    käyttäen pilkkua desimaalierottimena.
    """
    return f"{arvo:.2f}".replace(".", ",")


def viikonpaivan_nimi(paiva: date) -> str:
    """
    Palauttaa viikonpäivän nimen suomeksi (maanantai–sunnuntai).
    """
    nimet = [
        "maanantai",
        "tiistai",
        "keskiviikko",
        "torstai",
        "perjantai",
        "lauantai",
        "sunnuntai",
    ]
    return nimet[paiva.weekday()]


def muodosta_viikon_raportti(
    viikko_numero: int,
    paiva_summat: Dict[date, Dict[str, Tuple[float, float, float]]],
) -> str:
    """
    Muodostaa yhden viikon tekstiraportin merkkijonona.
    Mukana otsikko, taulukko-otsikot ja päiväkohtaiset rivit.
    """
    rivit: List[str] = []

    rivit.append(f"Viikon {viikko_numero} sähkönkulutus ja -tuotanto (kWh, vaiheittain)")
    rivit.append("")
    rivit.append(
        f"{'Päivä':<12} {'Pvm':<12} "
        f"{'Kulutus [kWh]':>26}   {'Tuotanto [kWh]':>26}"
    )
    rivit.append(
        f"{'':<12} {'(pv.kk.vvvv)':<12} "
        f"{'v1':>8}{'v2':>8}{'v3':>8}   {'v1':>8}{'v2':>8}{'v3':>8}"
    )
    rivit.append("-" * 75)

    # Päivät aikajärjestyksessä
    for paiva in sorted(paiva_summat.keys()):
        kul_v1, kul_v2, kul_v3 = paiva_summat[paiva]["kulutus"]
        tuo_v1, tuo_v2, tuo_v3 = paiva_summat[paiva]["tuotanto"]

        rivi = (
            f"{viikonpaivan_nimi(paiva):<12} {muotoile_pvm(paiva):<12} "
            f"{muotoile_kwh(kul_v1):>8}"
            f"{muotoile_kwh(kul_v2):>8}"
            f"{muotoile_kwh(kul_v3):>8}   "
            f"{muotoile_kwh(tuo_v1):>8}"
            f"{muotoile_kwh(tuo_v2):>8}"
            f"{muotoile_kwh(tuo_v3):>8}"
        )
        rivit.append(rivi)

    rivit.append("") 
    rivit.append("")  

    return "\n".join(rivit)


def kirjoita_yhteenveto(
    viikkodata: Dict[int, Dict[date, Dict[str, Tuple[float, float, float]]]],
    tiedoston_nimi: str,
) -> None:
    """
    Kirjoittaa kaikkien viikkojen raportit samaan tekstitiedostoon.
    """
    kaikki_rivit: List[str] = []

    for viikko in sorted(viikkodata.keys()):
        raportti = muodosta_viikon_raportti(viikko, viikkodata[viikko])
        kaikki_rivit.append(raportti)

    sisalto = "\n".join(kaikki_rivit)

    with open(tiedoston_nimi, "w", encoding="utf-8") as tiedosto:
        tiedosto.write(sisalto)


def main() -> None:
    """
    Pääfunktio:
    - lukee viikkojen 41, 42 ja 43 CSV-tiedostot
    - laskee jokaiselle viikolle päiväkohtaiset kWh-summat
    - kirjoittaa raportin tiedostoon yhteenveto.txt
    """
    viikkotiedostot = {
        41: "viikko41.csv",
        42: "viikko42.csv",
        43: "viikko43.csv",
    }

    viikkokohtaiset_summat: Dict[int, Dict[date, Dict[str, Tuple[float, float, float]]]] = {}

    for viikko_numero, tiedosto in viikkotiedostot.items():
        mittaukset = lue_data(tiedosto)
        paiva_summat = laske_paivasummat(mittaukset)
        viikkokohtaiset_summat[viikko_numero] = paiva_summat

    kirjoita_yhteenveto(viikkokohtaiset_summat, "yhteenveto.txt")


if __name__ == "__main__":
    print("Raportti kirjoitettu tiedostoon yhteenveto.txt")
    main()
   
