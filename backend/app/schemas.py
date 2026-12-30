from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints, model_validator

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)]
FreeText = Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)]


class Register(BaseModel):
    name: Name
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)


class Login(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=72)


class FromDb(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class UserOut(FromDb):
    id: str
    name: str
    email: str


class PatientIn(BaseModel):
    name: Name
    age: int = Field(ge=1, le=120)
    sex: Literal["Masculino", "Feminino", "Outro"]
    weight: float = Field(ge=1, le=500)
    height: float = Field(ge=30, le=260)
    activity_level: Literal["Sedentário", "Leve", "Moderado", "Intenso"]
    objective: Literal["Emagrecimento", "Ganho de Massa", "Manutenção"]
    restrictions: FreeText = ""
    pathologies: FreeText = ""
    preferences: FreeText = ""


class PatientOut(FromDb, PatientIn):
    id: str
    created_at: datetime


class DietResult(BaseModel):
    """Resposta esperada da IA."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    diet_plan: str = Field(min_length=1, max_length=15000)
    justification: str = Field(min_length=1, max_length=5000)
    daily_calories: int = Field(gt=0, le=10000)
    protein_percent: int = Field(ge=0, le=100)
    carbs_percent: int = Field(ge=0, le=100)
    fats_percent: int = Field(ge=0, le=100)

    @model_validator(mode="after")
    def macros_add_up(self):
        if self.protein_percent + self.carbs_percent + self.fats_percent != 100:
            raise ValueError("Os macronutrientes devem somar 100")
        return self


class DietOut(FromDb):
    id: str
    patient_id: str
    diet_plan: str
    justification: str
    daily_calories: int
    protein_percent: int
    carbs_percent: int
    fats_percent: int
    created_at: datetime
