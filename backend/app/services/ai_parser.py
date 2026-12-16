"""Parsarea comunicatelor de intrerupere cu Gemini (Task 14).

Nu depinde de FastAPI sau de baza de date: primeste textul si cheia API,
intoarce o ciorna validata. Erorile sunt exceptii proprii, transformate in
raspunsuri HTTP de router.
"""

import asyncio
import re
from datetime import date, datetime, time
from zoneinfo import ZoneInfo

import httpx2
from google import genai
from google.genai import errors, types
from pydantic import ValidationError

from app.schemas.ai import (
    AnnouncementParseResponse,
    LlmOutage,
    LlmResult,
    ParsedOutage,
    StreetRef,
)

DEFAULT_MODEL = "gemini-3.8-flash"
REQUEST_TIMEOUT_MS = 120_000
MAX_ATTEMPTS = 2  # prima incercare + o reincercare
RETRYABLE_CODES = {502, 503, 504}
RETRY_DELAY_S = 2
BUCHAREST_TZ = ZoneInfo("Europe/Bucharest")

SYSTEM_PROMPT = """\
Esti un asistent care extrage date structurate din comunicatele de intrerupere a utilitatilor \
din Municipiul Bucuresti (Termoenergetica, Apa Nova, Retele Electrice).

Reguli:
1. Creeaza cate o intrerupere pentru fiecare zona sau interval orar distinct din comunicat.
2. Extrage DOAR ce scrie in text. Nu inventa strazi, numere, sectoare sau ore. \
Daca o informatie lipseste, foloseste null sau lista goala.
3. Include doar intreruperile din Municipiul Bucuresti. Daca o intrare pare sa fie in alta \
localitate (ex: Chitila, Voluntari), n-o include si scrie motivul in notes.
4. Scrie numele strazilor in forma completa, fara prescurtari, ca sa poata fi geocodate: \
"Str." -> "Strada", "B-dul"/"B_dul"/"Bd." -> "Bulevardul", "Sos." -> "Soseaua", \
"Intr." -> "Intrarea", "Al." -> "Aleea", "Buc. Noi" -> "Bucurestii Noi". \
Nu schimba altfel numele strazii.
5. "FN", "fn" sau "f.n." inseamna "fara numar": pune numbers = null.
6. Orele sunt ora locala a Bucurestiului. Foloseste data de referinta pentru "azi", "maine" sau \
pentru date fara an. Daca se da doar ziua, fara ora, scrie doar data (YYYY-MM-DD). \
Nu scrie in notes ca lipseste ora: aplicatia adauga singura acest avertisment.
7. Apa calda si caldura (agent termic) inseamna heating. Apa rece/potabila inseamna water.
8. outage_type: "scheduled" pentru orice lucrare anuntata din timp, cu un interval stabilit \
(inclusiv reparatii programate); "unplanned" doar pentru o avarie aparuta pe loc, \
care afecteaza deja consumatorii.
9. Daca textul spune ca o lucrare nu afecteaza niciun consumator, n-o include si scrie in notes \
ca a fost exclusa si de ce.
10. Pune in notes orice ambiguitate pe care un dispecer trebuie s-o verifice.
"""


class AIParserError(Exception):
    status_code = 502


class AIParserUnavailable(AIParserError):
    """Modulul AI nu e configurat (lipseste cheia)."""

    status_code = 503


class AIParserUpstreamError(AIParserError):
    """Gemini nu a raspuns sau a raspuns cu un format invalid."""

    status_code = 502


async def parse_announcement(
    text: str,
    *,
    api_key: str,
    reference_date: date | None = None,
    model: str = DEFAULT_MODEL,
) -> AnnouncementParseResponse:
    if not api_key:
        raise AIParserUnavailable("Modulul AI nu este configurat: lipseste GEMINI_API_KEY.")

    reference_date = reference_date or datetime.now(BUCHAREST_TZ).date()
    prompt = f"Data de referinta: {reference_date.isoformat()}\n\nComunicat:\n{text.strip()}"
    config = types.GenerateContentConfig(
        system_instruction=SYSTEM_PROMPT,
        temperature=0,
        response_mime_type="application/json",
        response_json_schema=LlmResult.model_json_schema(),
    )

    client = genai.Client(api_key=api_key, http_options=types.HttpOptions(timeout=REQUEST_TIMEOUT_MS))
    async with client.aio as aclient:
        for attempt in range(1, MAX_ATTEMPTS + 1):
            try:
                response = await aclient.models.generate_content(model=model, contents=prompt, config=config)
                break
            except errors.APIError as exc:
                # 502/503/504 sunt erori temporare ale Gemini (suprasolicitare): mai incercam o data.
                if exc.code in RETRYABLE_CODES and attempt < MAX_ATTEMPTS:
                    await asyncio.sleep(RETRY_DELAY_S)
                    continue
                raise AIParserUpstreamError(f"Gemini a raspuns cu eroare {exc.code}: {exc.message}") from exc
            except httpx2.HTTPError as exc:
                raise AIParserUpstreamError(f"Gemini nu a putut fi contactat: {exc}") from exc

    if not response.text:
        raise AIParserUpstreamError("Gemini a intors un raspuns gol.")
    try:
        result = LlmResult.model_validate_json(response.text)
    except ValidationError as exc:
        raise AIParserUpstreamError("Gemini a intors un raspuns in format invalid.") from exc

    return build_response(result)


def build_response(result: LlmResult) -> AnnouncementParseResponse:
    """Verifica si normalizeaza raspunsul modelului. Nu apeleaza Gemini."""
    warnings = [note.strip() for note in result.notes if note.strip()]
    outages = [_build_outage(index, outage, warnings) for index, outage in enumerate(result.outages, start=1)]
    if not outages:
        warnings.append("Nu a fost gasita nicio intrerupere in Bucuresti in acest comunicat.")
    return AnnouncementParseResponse(outages=outages, warnings=warnings)


def _build_outage(index: int, outage: LlmOutage, warnings: list[str]) -> ParsedOutage:
    label = f"Intreruperea {index}"

    sectors = sorted({s for s in outage.sectors if 1 <= s <= 6})
    if len(sectors) != len(set(outage.sectors)):
        warnings.append(f"{label}: am ignorat sectoare invalide {sorted(set(outage.sectors) - set(sectors))}.")

    start = _to_datetime(outage.start_local, end_of_day=False, label=f"{label}, inceput", warnings=warnings)
    end = _to_datetime(outage.end_local, end_of_day=True, label=f"{label}, sfarsit", warnings=warnings)
    if start is None:
        warnings.append(f"{label}: lipseste data de inceput.")
    if end is None:
        warnings.append(f"{label}: lipseste termenul estimat de remediere.")
    if start and end and end <= start:
        warnings.append(f"{label}: sfarsitul este inaintea inceputului, l-am eliminat.")
        end = None

    streets = [
        StreetRef(street=s.street.strip(), numbers=_clean_numbers(s.numbers), intersection=_clean(s.intersection))
        for s in outage.streets
        if s.street.strip()
    ]
    if not streets and not outage.thermal_points:
        warnings.append(f"{label}: nu are nicio strada sau punct termic, zona nu poate fi estimata.")

    return ParsedOutage(
        utility_type=outage.utility_type,
        outage_type=outage.outage_type,
        streets=streets,
        thermal_points=[p.strip() for p in outage.thermal_points if p.strip()],
        sectors=sectors,
        start_time=start,
        estimated_end_time=end,
        description=outage.description.strip(),
    )


def _to_datetime(value: str | None, *, end_of_day: bool, label: str, warnings: list[str]) -> datetime | None:
    """Transforma ora locala in datetime cu fusul Europe/Bucharest (tine cont de ora de vara)."""
    if not value or not value.strip():
        return None
    value = value.strip()
    try:
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            warnings.append(f"{label}: ora nu este precizata, am folosit {'23:59' if end_of_day else '00:00'}.")
            day_time = time(23, 59) if end_of_day else time(0, 0)
            return datetime.combine(date.fromisoformat(value), day_time, tzinfo=BUCHAREST_TZ)
        parsed = datetime.fromisoformat(value)
    except ValueError:
        warnings.append(f"{label}: data '{value}' nu a putut fi interpretata.")
        return None
    # Modelul trebuie sa dea ora locala; daca adauga totusi un fus, il convertim.
    if parsed.tzinfo:
        return parsed.astimezone(BUCHAREST_TZ)
    return parsed.replace(tzinfo=BUCHAREST_TZ)


def _clean(value: str | None) -> str | None:
    value = (value or "").strip()
    return value or None


def _clean_numbers(value: str | None) -> str | None:
    """'FN' / 'f.n.' inseamna 'fara numar': nu e un numar care poate fi geocodat."""
    value = _clean(value)
    if value and re.fullmatch(r"(?i)f\.?\s*n\.?", value):
        return None
    return value
