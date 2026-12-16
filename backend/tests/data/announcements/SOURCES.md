# Comunicate de test pentru modulul AI (Task 14)

Texte publice, copiate din documentele oficiale ale furnizorilor (text extras din PDF,
fara modificari de continut; doar spatiile de la final de rand au fost eliminate).
Data din numele fisierului este data publicarii si se trimite parserului ca `reference_date`.

| Fisier | Furnizor | Sursa | Ce testeaza |
| --- | --- | --- | --- |
| `2026-10-23_cmteb_lucrari_sector4.txt` | Termoenergetica (CMTEB) | https://www.cmteb.ro/comunicate/20261023_Lucrari_la_sistemul_de_termoficare_din_setorul_4.pdf | lucrari programate, interval doar cu zile, fara ore |
| `2026-09-25_cmteb_lucrari_sectoarele_4_5.txt` | Termoenergetica (CMTEB) | https://www.cmteb.ro/comunicate/20260925_Lucrari_de_modernizare_la_sistemul_de_termoficare_din_sectoarele_.pdf | doua intreruperi in sectoare diferite, zona delimitata de strazi |
| `2025-12-08_cmteb_lucrari_si_avarii.txt` | Termoenergetica (CMTEB) | https://www.cmteb.ro/comunicate/20251208_Lucrari_la_sistemul_de_termoficare_din_capitala_-_08_decembrie_20.pdf | 11 intreruperi, amestec de reparatii/avarii si modernizari, ore exacte |
| `2026-12-14_retele_electrice_programate.txt` | Retele Electrice | https://www.reteleelectrice.ro/intreruperi/programate/ (PDF-ul saptamanii 14.12.2026 - 20.12.2026, doar sectiunea Bucuresti) | tabel cu mai multe zile si ore; prima intrare este de fapt in orasul Chitila |

Lipsesc deocamdata: un comunicat Apa Nova (site-ul refuza descarcarea automata) si o avarie
neanuntata publicata ca text, nu ca PDF.
