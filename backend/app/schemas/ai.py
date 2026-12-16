"""Scheme pentru modulul AI de parsare a comunicatelor (Task 14).

Exista doua seturi de modele:
- `Llm*`: formatul cerut de la Gemini (Structured Outputs). Orele sunt text local,
  fara fus orar, pentru ca modelul sa nu fie nevoit sa calculeze ora de vara/iarna.
- `Announcement*` si `ParsedOutage`: contractul API, cu ore in fusul Europe/Bucharest.

Rezultatul este intotdeauna o CIORNA: dispecerul il verifica inainte de publicare.
"""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field

UtilityType = Literal["water", "electricity", "heating"]
OutageType = Literal["unplanned", "scheduled"]  # aceleasi valori ca in models.Outage


# --- formatul cerut de la Gemini ---------------------------------------------

class LlmStreet(BaseModel):
    street: str = Field(description="Numele complet al strazii, ex: 'Strada Fainari', 'Bulevardul Lacul Tei'.")
    numbers: str | None = Field(
        description="Numerele sau blocurile mentionate pentru aceasta strada, ex: '19', '10-24', 'bl. A1'. null daca lipsesc."
    )
    intersection: str | None = Field(
        description="Strada cu care se intersecteaza, daca textul o precizeaza. null altfel."
    )


class LlmOutage(BaseModel):
    utility_type: UtilityType = Field(
        description="water = apa rece/potabila; electricity = energie electrica; heating = agent termic, caldura sau apa calda."
    )
    outage_type: OutageType = Field(
        description="unplanned = avarie, defect, remediere; scheduled = lucrari programate, modernizare, mentenanta."
    )
    streets: list[LlmStreet] = Field(description="Strazile afectate sau pe care se lucreaza, exact cum apar in text.")
    thermal_points: list[str] = Field(description="Punctele termice numite explicit, ex: 'PT 5 Lira'. Lista goala daca nu apar.")
    sectors: list[int] = Field(description="Sectoarele Bucurestiului (1-6) mentionate explicit pentru aceasta intrerupere.")
    start_local: str | None = Field(
        description="Inceputul, ora locala Bucuresti: 'YYYY-MM-DDTHH:MM' sau 'YYYY-MM-DD' daca ora lipseste. null daca lipseste."
    )
    end_local: str | None = Field(
        description="Sfarsitul estimat, acelasi format ca start_local. null daca lipseste."
    )
    description: str = Field(description="Rezumat de o propozitie, in romana.")


class LlmResult(BaseModel):
    outages: list[LlmOutage]
    notes: list[str] = Field(
        description="Ambiguitati pe care dispecerul trebuie sa le verifice (localitati in afara Bucurestiului, date neclare etc.)."
    )


# --- contractul API --------------------------------------------------------

class AnnouncementParseRequest(BaseModel):
    text: str = Field(min_length=20, max_length=20_000, description="Textul brut al comunicatului.")
    reference_date: date | None = Field(
        default=None,
        description="Data publicarii comunicatului, pentru expresii ca 'maine'. Implicit: data de azi.",
    )


class StreetRef(BaseModel):
    street: str
    numbers: str | None = None
    intersection: str | None = None


class ParsedOutage(BaseModel):
    utility_type: UtilityType
    outage_type: OutageType
    streets: list[StreetRef]
    thermal_points: list[str]
    sectors: list[int]
    start_time: datetime | None
    estimated_end_time: datetime | None
    description: str


class AnnouncementParseResponse(BaseModel):
    outages: list[ParsedOutage]
    warnings: list[str] = Field(default_factory=list)
