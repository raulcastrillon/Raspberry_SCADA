import React, { useState } from "react";
import Tabs from "@components/Tabs";
import Loading from "@components/Loading";

export default function Admin() {
  const [showForm, setShowForm] = useState(false);
  const [WifiForm, setWifiForm] = useState(null);
  const [isLoading, setIsLoading] = useState(false); // Estado para manejar el loading

  const toggleForm = async () => {
    if (!WifiForm) {
      setIsLoading(true); // Activar loading
      const mod = await import("@pages/Wifi.jsx");
      const cached = mod.default || mod;
      setWifiForm(cached); // Actualizar directamente con el valor importado
      setIsLoading(false); // Desactivar loading
    }
    setShowForm(!showForm);
  };

  return (
    <Tabs tabs={["Tab 1", "Tab 2"]} onClick={toggleForm}>
      {isLoading && <Loading />}
      {showForm && WifiForm && <WifiForm />}
    </Tabs>
  );
}
