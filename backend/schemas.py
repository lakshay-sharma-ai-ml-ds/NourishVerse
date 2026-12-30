from datetime import date
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator, model_validator

from .services.culinary import norm

Stage = Literal["materna", "tinybites"]
Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
Password = Annotated[str, StringConstraints(min_length=12, max_length=128)]

class Model(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, allow_inf_nan=False)

class Credentials(Model):
    email: Annotated[str, StringConstraints(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$", max_length=254)]
    password: Password

class Registration(Credentials):
    name: Text
    consent: Literal[True]

class Recovery(Credentials):
    recovery: Annotated[str, StringConstraints(min_length=30, max_length=128)]

class VerifyPassword(Model):
    password: Password

Num = float | None

class Profile(Model):
    name: Text
    diet: Literal["any", "vegan", "vegetarian", "eggetarian"] = "any"
    budget: float | None = Field(None, gt=0, le=1000000)
    minutes: int | None = Field(None, ge=1, le=1440)
    trimester: int | None = Field(None, ge=1, le=3)
    birth_date: date | None = None
    ready: bool = False
    complementary: bool = False
    legal_caregiver: bool = False
    feeding: Literal["milk", "formula", "mixed", "prefer not to say"] = "prefer not to say"
    allergies: list[Text] = Field(default_factory=list, max_length=30)
    aversions: list[Text] = Field(default_factory=list, max_length=30)
    restrictions: list[Text] = Field(default_factory=list, max_length=30)
    preferred: list[Text] = Field(default_factory=list, max_length=30)
    sensory: list[Text] = Field(default_factory=list, max_length=12)
    facilities: list[Text] = Field(default_factory=list, max_length=20)
    sensitive_consent: Literal[True]
    # MaternaAI
    mother_stage: Literal["pregnant", "lactating", "postpartum"] = "pregnant"
    due_date: date | None = None
    baby_birth_date: date | None = None
    age: int | None = Field(None, ge=14, le=60)
    height_cm: Num = Field(None, ge=120, le=210)
    pre_weight_kg: Num = Field(None, ge=30, le=200)
    current_weight_kg: Num = Field(None, ge=30, le=220)
    activity: Literal["sedentary", "moderate", "active"] = "moderate"
    conditions: list[Text] = Field(default_factory=list, max_length=12)
    supplements: list[Text] = Field(default_factory=list, max_length=12)
    cuisine: str = Field("", max_length=60)
    # TinyBites
    sex: Literal["girl", "boy", "unspecified"] = "unspecified"
    birth_weight_kg: Num = Field(None, ge=0.4, le=6)
    gestation_weeks: int | None = Field(None, ge=22, le=44)
    texture_stage: str = Field("", max_length=40)
    family_allergies: list[Text] = Field(default_factory=list, max_length=12)
    pediatrician: str = Field("", max_length=100)

    @field_validator("allergies", "aversions", "restrictions", "preferred")
    @classmethod
    def terms(cls, value):
        return sorted({normalized for term in value if (normalized := norm(term))})

class Meal(Model):
    recipe: Annotated[str, StringConstraints(min_length=1, max_length=120)]
    day: date
    meal: Literal["Breakfast", "Lunch", "Dinner", "Snack"]
    portions: float = Field(ge=0.1, le=20)

METRICS = {"kcal", "protein", "carbs", "fat", "fiber", "iron", "calcium", "folate", "vitc", "omega3", "zinc",
           "mood", "energy", "nausea", "sleep", "weight", "glasses"}

class Journal(Model):
    kind: Literal["wellbeing", "acceptance", "introduction", "growth", "intake", "update", "meal", "water", "vitals"]
    metrics: dict[str, float] = Field(default_factory=dict, max_length=17)
    recipe_key: str = Field("", max_length=60)
    day: date
    item: Text
    note: str = Field("", max_length=800)
    group: str = Field("", max_length=80)
    preparation: str = Field("", max_length=100)
    outcome: Literal["", "Tolerated", "Uncertain", "Reaction", "Accepted", "Declined"] = ""
    value: float | None = Field(None, gt=0, le=10000)
    unit: str = Field("", max_length=20)
    recipe_id: str = Field("", max_length=120)

    @model_validator(mode="after")
    def validate_entry(self):
        if self.day > date.today():
            raise ValueError("Use today or an earlier date.")
        if self.kind == "introduction" and (self.outcome not in {"Tolerated", "Uncertain", "Reaction"} or not self.preparation or not self.group):
            raise ValueError("Record preparation, food group and observed response.")
        if self.kind == "growth" and not (self.value and self.unit in {"kg", "cm"}):
            raise ValueError("Enter a measurement in kg or cm.")
        if self.kind == "intake" and not (self.recipe_id and self.value and self.value <= 20):
            raise ValueError("Select a recipe and enter up to 20 portions.")
        if set(self.metrics) - METRICS or any(not 0 <= v <= 10000 for v in self.metrics.values()):
            raise ValueError("Unsupported tracking metric.")
        if self.kind == "water" and not (self.value and self.value <= 30):
            raise ValueError("Enter 1–30 glasses.")
        return self

class AgentAsk(Model):
    prompt: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=600)]
    preset: str = Field("", max_length=40)

class Report(Model):
    report_date: date
    kind: Literal["Blood test (CBC)", "Thyroid profile", "Glucose / OGTT", "Ultrasound", "Vitamin panel", "Blood pressure", "Growth check", "Prescription", "Other"]
    title: Text
    details: dict[str, float] = Field(default_factory=dict, max_length=20)
    notes: str = Field("", max_length=1500)
    image: str = Field("", max_length=7_000_000)

    @field_validator("details")
    @classmethod
    def known(cls, value):
        allowed = {"hb", "ferritin", "tsh", "fasting_glucose", "ogtt_2h", "hba1c", "systolic", "diastolic", "vitamin_d", "b12",
                   "platelets", "weight", "length", "head", "gestation_weeks", "efw_g"}
        if set(value) - allowed or any(not 0 <= v <= 100000 for v in value.values()):
            raise ValueError("Unsupported report value.")
        return value

class Invite(Model):
    email: Text
    can_log: bool = True
    can_plan: bool = False

class Optimize(Model):
    profiles: list[UUID] = Field(min_length=1, max_length=2)
    pantry: list[Text] = Field(default_factory=list, max_length=50)

class Cocktail(Model):
    ingredients: list[Text] = Field(min_length=1, max_length=30)
    page: int = Field(1, ge=1, le=100)
