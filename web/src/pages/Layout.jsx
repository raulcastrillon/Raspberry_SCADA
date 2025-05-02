import React, {
  render,
  useState,
  setRerender,
} from "@ui/microreact";
import Tabs from "@components/Tabs";
import "@ui/ui.css";

function App() {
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
      {isLoading && <div className="loading">Loading...</div>}
      {showForm && WifiForm && <WifiForm />}
    </Tabs>
  );
}

function rerender() {
  document.getElementById("app").innerHTML = ""; // Limpiar el contenedor antes de renderizar
  render(<App />, document.getElementById("app"));
}

setRerender(rerender);

rerender();
