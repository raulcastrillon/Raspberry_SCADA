import React, { render, useState, setRerender } from "react";
import TextField from "@components/TextField";
import Stack from "@components/Stack";
import Button from "@components/Button";
import Loading from "@components/Loading";
import Paper from "@components/Paper";

export default function App() {
  const [MainLayout, setMainLayout] = useState(null);
  const [formData, setFormData] = useState({ user: "", password: "" });
  const [isLoading, setIsLoading] = useState(false); // Estado para manejar el loading

  const handleChange = (event) => {
    const { name, value } = event.target;
    setFormData({ ...formData, [name]: value });
  };

  const handleSubmit = (e) => {
    setIsLoading(true); // Activar loading
    fetch("/api/user", {
      method: "POST",
      body: JSON.stringify(formData),
      headers: { "Content-type": "application/json; charset=UTF-8" },
    })
      .then((res) => res.json())
      .then(async (data) => {
        if (data.error) {
          alert(data.error);
          setIsLoading(false); // Desactivar loading
          return;
        }
        const mod = await import("@pages/Admin.jsx");
        const cached = mod.default || mod;
        setMainLayout(cached); // Actualizar directamente con el valor importado
      });
  };

  return MainLayout ? (
    <MainLayout />
  ) : (
    <Paper>
      <Stack>
        <img src="logo.webp"/>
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

function rerender() {
  document.getElementById("app").innerHTML = ""; // Limpiar el contenedor antes de renderizar
  render(<App />, document.getElementById("app"));
}

setRerender(rerender);
