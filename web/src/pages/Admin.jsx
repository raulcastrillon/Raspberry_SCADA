import { useState } from "preact/hooks";
import Tabs from "@components/Tabs";
import Loading from "@components/Loading";

export default function Admin() {
  const [Tab, setTab] = useState(null);
  const [isLoading, setIsLoading] = useState(false); // Estado para manejar el loading

  const onTabWifi = async (event) => {
    setIsLoading(true); // Activar loading
    let mod = null; // Reiniciar el módulo
    switch (event.target.innerText) {
      case "Tab 1":
        setTab(() => null);
        mod = await import("@pages/Wifi.jsx");
        setTab(() => mod.default || mod);
        break;
      case "Tab 2":
        setTab(() => null);
        mod = await import("@pages/Sensors.jsx");
        setTab(() => mod.default || mod);
        break;
    }
    setIsLoading(false); // Desactivar loading
  };

  return (
    <Tabs tabs={["Tab 1", "Tab 2"]} onClick={onTabWifi}>
      {isLoading && <Loading />}
      {Tab && <Tab />}
    </Tabs>
  );
}
