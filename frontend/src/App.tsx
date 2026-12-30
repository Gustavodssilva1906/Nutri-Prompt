import { useQuery } from "@tanstack/react-query";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { api, ApiError, type User } from "./lib/api";
import Home from "./Home";
import Login from "./Login";

export default function App() {
  const me = useQuery({
    queryKey: ["me"],
    queryFn: () =>
      api<User>("/auth/me").catch((error) => {
        if (error instanceof ApiError && error.status === 401) return null;
        throw error;
      }),
  });

  if (me.isLoading) return <p className="p-8 text-center text-gray-500">Carregando...</p>;
  if (me.isError)
    return (
      <Alert variant="destructive" className="m-8 w-auto">
        <AlertDescription>{me.error.message}</AlertDescription>
      </Alert>
    );
  return me.data ? <Home user={me.data} /> : <Login />;
}
