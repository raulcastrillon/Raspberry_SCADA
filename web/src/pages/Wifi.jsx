import React, { useState } from "react";
import TextField from "@components/TextField";
import Stack from "@components/Stack";
import Button from "@components/Button";

export default function LazyForm() {
  const [formData, setFormData] = useState({ name: "", email: "" });

  const handleChange = (event) => {
    const { name, value } = event.target;
    setFormData({ ...formData, [name]: value });
  };

  const handleSubmit = (e) => {
    fetch("/config", {
      method: "POST",
      body: JSON.stringify(formData),
      headers: { "Content-type": "application/json; charset=UTF-8" },
    })
      .then((res) => res.json())
      .then((data) => (data)=>{
        if (data.error) {
          console.error("Error:", data.error);
          return;
        }
        const mod = import("@pages/Admin.jsx");
        const cached = mod.default || mod;
        setMainLayout(cached); // Actualizar directamente con el valor importado
      });
  };

  return (
    <Stack>
      <TextField
        label="Name"
        name="name"
        value={formData.name}
        onChange={handleChange}
      />
      <TextField
        label="Email"
        type="email"
        name="email"
        value={formData.email}
        onChange={handleChange}
      />
      <Button onClick={handleSubmit} label="Aceptar" />
    </Stack>
  );
}
