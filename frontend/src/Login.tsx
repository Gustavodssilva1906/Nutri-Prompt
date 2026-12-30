import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { api, type User } from "./lib/api";

export default function Login() {
  const queryClient = useQueryClient();
  const [creating, setCreating] = useState(false);
  const [form, setForm] = useState({ name: "", email: "", password: "" });

  const submit = useMutation({
    mutationFn: () =>
      creating
        ? api<User>("/auth/register", form)
        : api<User>("/auth/login", { email: form.email, password: form.password }),
    onSuccess: (user) => queryClient.setQueryData(["me"], user),
  });

  const field = (id: keyof typeof form, label: string, type: string, extra = {}) => (
    <div className="space-y-2">
      <Label htmlFor={id}>{label}</Label>
      <Input id={id} type={type} required value={form[id]} {...extra}
        onChange={(e) => setForm({ ...form, [id]: e.target.value })} />
    </div>
  );

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-blue-50 to-indigo-100 p-4">
      <Card className="w-full max-w-md">
        <CardHeader className="text-center">
          <CardTitle className="text-2xl">NutriPrompt</CardTitle>
          <CardDescription>Gerador de dietas com IA para nutricionistas</CardDescription>
        </CardHeader>
        <CardContent>
          <form className="space-y-4" onSubmit={(e: FormEvent) => { e.preventDefault(); submit.mutate(); }}>
            {creating && field("name", "Seu nome", "text")}
            {field("email", "E-mail", "email", { autoComplete: "email" })}
            {field("password", "Senha", "password", {
              minLength: creating ? 8 : 1,
              maxLength: 72,
              autoComplete: creating ? "new-password" : "current-password",
            })}
            {submit.error && (
              <Alert variant="destructive">
                <AlertDescription>{submit.error.message}</AlertDescription>
              </Alert>
            )}
            <Button type="submit" className="w-full" disabled={submit.isPending}>
              {creating ? "Criar conta" : "Entrar"}
            </Button>
            <Button type="button" variant="link" className="w-full"
              onClick={() => { setCreating(!creating); submit.reset(); }}>
              {creating ? "Já tenho conta" : "Criar uma conta"}
            </Button>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}
