export class ApiError extends Error {
  constructor(message: string, public status: number) {
    super(message);
  }
}

export async function api<T>(path: string, body?: unknown, method = body ? "POST" : "GET"): Promise<T> {
  const response = await fetch(`/api${path}`, {
    method,
    headers: body ? { "Content-Type": "application/json" } : undefined,
    body: body ? JSON.stringify(body) : undefined,
  }).catch(() => {
    throw new ApiError("Sem conexão com o servidor.", 0);
  });
  if (!response.ok) {
    const data = await response.json().catch(() => null);
    throw new ApiError(data?.detail ?? "Erro inesperado no servidor.", response.status);
  }
  return response.status === 204 ? (undefined as T) : response.json();
}

export type User = { id: string; name: string; email: string };

export type PatientForm = {
  name: string; age: string; sex: string; weight: string; height: string;
  activity_level: string; objective: string;
  restrictions: string; pathologies: string; preferences: string;
};

export type Patient = Omit<PatientForm, "age" | "weight" | "height"> & {
  id: string; age: number; weight: number; height: number;
};

export type Diet = {
  id: string; patient_id: string; diet_plan: string; justification: string;
  daily_calories: number; protein_percent: number; carbs_percent: number;
  fats_percent: number; created_at: string;
};
