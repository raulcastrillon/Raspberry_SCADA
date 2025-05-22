import { useState, useEffect } from "preact/hooks";
import TextField from "@components/TextField";
import Stack from "@components/Stack";
import Button from "@components/Button";
import Loading from "@components/Loading";
import Paper from "@components/Paper";
import Label from "@components/Label";
import "./app.css";

const error_msg =
  "🛜 Fracttal Sense device not detected yet. Please make sure your device is in Access Point mode.";

export default function App() {
  const [AppLayout, setAppLayout] = useState(null);
  const [mac, setMac] = useState(error_msg);
  const [error, setError] = useState(true);
  const [formData, setFormData] = useState({ user: "", password: "" });
  const [isLoading, setIsLoading] = useState(false); // Estado para manejar el loading

  useEffect(() => {
    const fetchMac = async () => {
      try {
        const controller = new AbortController();
        const timeoutId = setTimeout(() => controller.abort(), 5000); // 5 segundos
        const response = await fetch("/api/mac", { signal: controller.signal });
        const data = await response.json();
        clearTimeout(timeoutId); // Limpiar el timeout si la respuesta llega a tiempo
        if (!response.ok) {
          setMac(error_msg);
          setError(true);
          return;
        }
        if (data && data.mac) {
          setMac(`Connected: ${data.mac}`);
          setError(false);
        }
      } catch (error) {
        setMac(error_msg);
        setError(true);
        console.log("Fetch:", error);
      }
    };

    fetchMac();
    setInterval(() => fetchMac(), 5000);

    window.addEventListener("offline", () => {
      setMac(error_msg);
      setError(true);
    });
  }, []);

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

      const resData = await response.json();
      if (!response.ok) {
        console.error("Error:", resData);
        alert(`Error: ${resData.detail}`);
        setIsLoading(false);
        return;
      }

      const mod = await import("@pages/Admin");
      setAppLayout(() => mod.default || mod); // Actualizar directamente con el valor importado
    } catch (error) {
      setMac(error_msg);
    }
    setIsLoading(false); // Desactivar loading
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
      <Label
        style={{
          fontSize: 10,
          color: error ? "red" : "green",
          textAlign: "center",
          display: "block",
        }}
      >
        {mac}
      </Label>
    </Paper>
  );
}
