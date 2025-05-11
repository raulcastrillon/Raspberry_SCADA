import { useState } from "preact/hooks";
import TextField from "@components/TextField";
import Stack from "@components/Stack";
import Button from "@components/Button";
import Loading from "@components/Loading";
import Paper from "@components/Paper";
import "./app.css";

export default function App() {
  const [AppLayout, setAppLayout] = useState(null);
  const [formData, setFormData] = useState({ user: "", password: "" });
  const [isLoading, setIsLoading] = useState(false); // Estado para manejar el loading

  const handleChange = (event) => {
    const { name, value } = event.target;
    setFormData({ ...formData, [name]: value.trim() });
  };

  const handleSubmit = async () => {
    setIsLoading(true); // Activar loading
    try {
      const response = await fetch("/api/user", {
        method: "POST",
        body: JSON.stringify(formData),
        headers: { "Content-type": "application/json; charset=UTF-8" },
      });

      setIsLoading(false);
      const resData = await response.json();
      if (!response.ok) {
        console.error("Error:", resData);
        alert(`Error: ${resData.detail}`);
        return;
      }

      const mod = await import("@pages/Admin");
      setIsLoading(false); // Desactivar loading
      setAppLayout(() => mod.default || mod); // Actualizar directamente con el valor importado
    } catch (error) {
      setIsLoading(false); // Desactivar loading
      alert(`Error: ${error.message}`);
    }
  };

  return AppLayout ? (
    <AppLayout />
  ) : (
    <Paper>
      <Stack>
        <img src="logo.webp" />
        <TextField
          label="User"
          name="user"
          value={formData.user}
          onChange={handleChange}
        />
        <TextField
          label="Password"
          name="password"
          type="password"
          value={formData.password}
          onChange={handleChange}
        />
        <Button onClick={handleSubmit} label="Aceptar" />
        {isLoading && <Loading />}
      </Stack>
    </Paper>
  );
}
