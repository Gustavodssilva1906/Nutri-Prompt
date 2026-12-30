import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";
import { Loader2 } from "lucide-react";
import Markdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Textarea } from "@/components/ui/textarea";
import { api, type Diet, type Patient, type PatientForm, type User } from "./lib/api";

const EMPTY: PatientForm = {
  name: "", age: "", sex: "Masculino", weight: "", height: "",
  activity_level: "Moderado", objective: "Manutenção",
  restrictions: "", pathologies: "", preferences: "",
};

export default function Home({ user }: { user: User }) {
  const queryClient = useQueryClient();
  const [activeTab, setActiveTab] = useState("patients");
  const [patientForm, setPatientForm] = useState(EMPTY);

  const patientsQuery = useQuery({ queryKey: ["patients"], queryFn: () => api<Patient[]>("/patients") });
  const dietsQuery = useQuery({ queryKey: ["diets"], queryFn: () => api<Diet[]>("/diets") });

  const createPatientMutation = useMutation({
    mutationFn: (form: PatientForm) => api<Patient>("/patients", form),
    onSuccess: () => {
      setPatientForm(EMPTY);
      return queryClient.invalidateQueries({ queryKey: ["patients"] });
    },
  });

  const generateDietMutation = useMutation({
    mutationFn: (patientId: string) => api<Diet>(`/patients/${patientId}/diets`, undefined, "POST"),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ["diets"] });
      setActiveTab("diets");
    },
  });

  const logoutMutation = useMutation({
    mutationFn: () => api<void>("/auth/logout", undefined, "POST"),
    onSuccess: () => {
      queryClient.setQueryData(["me"], null);
      // não deixa dados de uma conta para a próxima
      queryClient.removeQueries({ predicate: (query) => query.queryKey[0] !== "me" });
    },
  });

  const handleCreatePatient = (e: FormEvent) => {
    e.preventDefault();
    createPatientMutation.mutate(patientForm);
  };

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <div className="bg-white border-b border-gray-200">
        <div className="container mx-auto px-4 py-6">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <h1 className="text-2xl font-bold text-gray-900">NutriPrompt</h1>
            </div>
            <div className="text-sm text-gray-600">
              Bem-vindo, <span className="font-semibold">{user.name}</span>
              <Button variant="outline" size="sm" className="ml-3" onClick={() => logoutMutation.mutate()}>
                Sair
              </Button>
            </div>
          </div>
        </div>
      </div>

      {/* Main Content */}
      <div className="container mx-auto px-4 py-8">
        <Tabs value={activeTab} onValueChange={setActiveTab} className="w-full">
          <TabsList className="grid w-full grid-cols-2">
            <TabsTrigger value="patients">Pacientes</TabsTrigger>
            <TabsTrigger value="diets">Dietas Geradas</TabsTrigger>
          </TabsList>

          {/* Tab: Pacientes */}
          <TabsContent value="patients" className="space-y-6">
            {/* Formulário de Criar Paciente */}
            <Card>
              <CardHeader>
                <CardTitle>Novo Paciente</CardTitle>
                <CardDescription>Preencha os dados do paciente para gerar uma dieta personalizada</CardDescription>
              </CardHeader>
              <CardContent>
                <form onSubmit={handleCreatePatient} className="space-y-6">
                  {/* Dados Básicos */}
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <div className="space-y-2">
                      <Label htmlFor="name">Nome do Paciente</Label>
                      <Input
                        id="name"
                        placeholder="João Silva"
                        value={patientForm.name}
                        onChange={(e) => setPatientForm({ ...patientForm, name: e.target.value })}
                        required
                      />
                    </div>

                    <div className="space-y-2">
                      <Label htmlFor="age">Idade</Label>
                      <Input
                        id="age"
                        type="number"
                        placeholder="35"
                        value={patientForm.age}
                        onChange={(e) => setPatientForm({ ...patientForm, age: e.target.value })}
                        required
                      />
                    </div>

                    <div className="space-y-2">
                      <Label htmlFor="sex">Sexo</Label>
                      <Select value={patientForm.sex} onValueChange={(value) => setPatientForm({ ...patientForm, sex: value })}>
                        <SelectTrigger id="sex">
                          <SelectValue />
                        </SelectTrigger>
                        <SelectContent>
                          <SelectItem value="Masculino">Masculino</SelectItem>
                          <SelectItem value="Feminino">Feminino</SelectItem>
                          <SelectItem value="Outro">Outro</SelectItem>
                        </SelectContent>
                      </Select>
                    </div>

                    <div className="space-y-2">
                      <Label htmlFor="weight">Peso (kg)</Label>
                      <Input
                        id="weight"
                        step="any"
                        type="number"
                        placeholder="95"
                        value={patientForm.weight}
                        onChange={(e) => setPatientForm({ ...patientForm, weight: e.target.value })}
                        required
                      />
                    </div>

                    <div className="space-y-2">
                      <Label htmlFor="height">Altura (cm)</Label>
                      <Input
                        id="height"
                        step="any"
                        type="number"
                        placeholder="180"
                        value={patientForm.height}
                        onChange={(e) => setPatientForm({ ...patientForm, height: e.target.value })}
                        required
                      />
                    </div>

                    <div className="space-y-2">
                      <Label htmlFor="activity_level">Nível de Atividade</Label>
                      <Select value={patientForm.activity_level} onValueChange={(value) => setPatientForm({ ...patientForm, activity_level: value })}>
                        <SelectTrigger id="activity_level">
                          <SelectValue />
                        </SelectTrigger>
                        <SelectContent>
                          <SelectItem value="Sedentário">Sedentário</SelectItem>
                          <SelectItem value="Leve">Leve</SelectItem>
                          <SelectItem value="Moderado">Moderado</SelectItem>
                          <SelectItem value="Intenso">Intenso</SelectItem>
                        </SelectContent>
                      </Select>
                    </div>

                    <div className="space-y-2">
                      <Label htmlFor="objective">Objetivo</Label>
                      <Select value={patientForm.objective} onValueChange={(value) => setPatientForm({ ...patientForm, objective: value })}>
                        <SelectTrigger id="objective">
                          <SelectValue />
                        </SelectTrigger>
                        <SelectContent>
                          <SelectItem value="Emagrecimento">Emagrecimento</SelectItem>
                          <SelectItem value="Ganho de Massa">Ganho de Massa</SelectItem>
                          <SelectItem value="Manutenção">Manutenção</SelectItem>
                        </SelectContent>
                      </Select>
                    </div>
                  </div>

                  {/* Dados Clínicos */}
                  <div className="space-y-4">
                    <div className="space-y-2">
                      <Label htmlFor="restrictions">Restrições/Alergias</Label>
                      <Textarea
                        id="restrictions"
                        placeholder="Ex: Intolerância à lactose, alergia a amendoim..."
                        value={patientForm.restrictions}
                        onChange={(e) => setPatientForm({ ...patientForm, restrictions: e.target.value })}
                        className="h-20"
                      />
                    </div>

                    <div className="space-y-2">
                      <Label htmlFor="pathologies">Patologias Relevantes</Label>
                      <Textarea
                        id="pathologies"
                        placeholder="Ex: Diabetes tipo 2, hipertensão..."
                        value={patientForm.pathologies}
                        onChange={(e) => setPatientForm({ ...patientForm, pathologies: e.target.value })}
                        className="h-20"
                      />
                    </div>

                    <div className="space-y-2">
                      <Label htmlFor="preferences">Preferências Alimentares</Label>
                      <Textarea
                        id="preferences"
                        placeholder="Ex: Gosta de carnes brancas, não gosta de abacate..."
                        value={patientForm.preferences}
                        onChange={(e) => setPatientForm({ ...patientForm, preferences: e.target.value })}
                        className="h-20"
                      />
                    </div>
                  </div>

                  {createPatientMutation.error && (
                    <Alert variant="destructive">
                      <AlertTitle>Paciente não criado</AlertTitle>
                      <AlertDescription>
                        {createPatientMutation.error.message}
                      </AlertDescription>
                    </Alert>
                  )}

                  <Button type="submit" disabled={createPatientMutation.isPending} className="w-full">
                    {createPatientMutation.isPending ? (
                      <>
                        <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                        Criando...
                      </>
                    ) : (
                      "Criar Paciente"
                    )}
                  </Button>
                </form>
              </CardContent>
            </Card>

            {/* Lista de Pacientes */}
            <div>
              <h2 className="text-xl font-semibold mb-4">Meus Pacientes</h2>
              {generateDietMutation.error && (
                <Alert variant="destructive" className="mb-4">
                  <AlertTitle>Dieta não gerada</AlertTitle>
                  <AlertDescription>{generateDietMutation.error.message}</AlertDescription>
                </Alert>
              )}
              {patientsQuery.error && <p className="mb-4 text-red-700">{patientsQuery.error.message}</p>}
              {patientsQuery.isLoading ? (
                <Card>
                  <CardContent className="pt-6">
                    <div className="flex justify-center">
                      <Loader2 className="h-6 w-6 animate-spin text-gray-400" />
                    </div>
                  </CardContent>
                </Card>
              ) : patientsQuery.data && patientsQuery.data.length > 0 ? (
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  {patientsQuery.data.map((patient) => (
                    <Card key={patient.id}>
                      <CardHeader>
                        <CardTitle className="text-lg">{patient.name}</CardTitle>
                        <CardDescription>
                          {patient.age} anos • {patient.sex}
                        </CardDescription>
                      </CardHeader>
                      <CardContent className="space-y-3">
                        <div className="grid grid-cols-2 gap-2 text-sm">
                          <div>
                            <span className="text-gray-600">Peso:</span> {patient.weight} kg
                          </div>
                          <div>
                            <span className="text-gray-600">Altura:</span> {patient.height} cm
                          </div>
                          <div>
                            <span className="text-gray-600">Objetivo:</span> {patient.objective}
                          </div>
                          <div>
                            <span className="text-gray-600">Atividade:</span> {patient.activity_level}
                          </div>
                        </div>
                        <Button
                          onClick={() => generateDietMutation.mutate(patient.id)}
                          disabled={generateDietMutation.isPending}
                          className="w-full"
                          variant="default"
                        >
                          {generateDietMutation.isPending && generateDietMutation.variables === patient.id ? (
                            <>
                              <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                              Gerando...
                            </>
                          ) : (
                            "Gerar Dieta"
                          )}
                        </Button>
                      </CardContent>
                    </Card>
                  ))}
                </div>
              ) : (
                <Card>
                  <CardContent className="pt-6 text-center text-gray-500">
                    Nenhum paciente criado ainda. Crie um novo paciente para começar.
                  </CardContent>
                </Card>
              )}
            </div>
          </TabsContent>

          {/* Tab: Dietas Geradas */}
          <TabsContent value="diets" className="space-y-6">
            <h2 className="text-xl font-semibold">Dietas Geradas</h2>
            {dietsQuery.error && <p className="text-red-700">{dietsQuery.error.message}</p>}
            {dietsQuery.isLoading ? (
              <Card>
                <CardContent className="pt-6">
                  <div className="flex justify-center">
                    <Loader2 className="h-6 w-6 animate-spin text-gray-400" />
                  </div>
                </CardContent>
              </Card>
            ) : dietsQuery.data && dietsQuery.data.length > 0 ? (
              <div className="space-y-4">
                {dietsQuery.data.map((diet) => (
                  <Card key={diet.id}>
                    <CardHeader>
                      <CardTitle className="text-lg">Dieta - {patientsQuery.data?.find((p) => p.id === diet.patient_id)?.name ?? "Paciente"}</CardTitle>
                      <CardDescription>
                        Calorias diárias: {diet.daily_calories} kcal. Proteínas {diet.protein_percent}%,
                        carboidratos {diet.carbs_percent}%, gorduras {diet.fats_percent}%. Criada em{" "}
                        {new Date(diet.created_at).toLocaleDateString("pt-BR")}.
                      </CardDescription>
                    </CardHeader>
                    <CardContent className="space-y-4">
                      <div>
                        <h3 className="font-semibold mb-2">Plano Alimentar</h3>
                        <div className="bg-gray-50 p-4 rounded-md text-sm overflow-x-auto max-h-96 overflow-y-auto">
                          {diet.diet_plan ? (
                            <div className="prose prose-sm max-w-none prose-td:border prose-th:border prose-td:px-2 prose-th:px-2">
                              <Markdown remarkPlugins={[remarkGfm]}>{diet.diet_plan}</Markdown>
                            </div>
                          ) : (
                            <p className="text-gray-500">Nenhum plano disponível</p>
                          )}
                        </div>
                      </div>

                      {diet.justification && (
                        <div>
                          <h3 className="font-semibold mb-2">Justificativa Técnica</h3>
                          <div className="bg-blue-50 p-4 rounded-md text-sm">
                            <p className="text-gray-700">{diet.justification}</p>
                          </div>
                        </div>
                      )}
                    </CardContent>
                  </Card>
                ))}
              </div>
            ) : (
              <Card>
                <CardContent className="pt-6 text-center text-gray-500">
                  Nenhuma dieta gerada ainda. Crie um paciente e gere uma dieta.
                </CardContent>
              </Card>
            )}
          </TabsContent>
        </Tabs>
      </div>
    </div>
  );
}
