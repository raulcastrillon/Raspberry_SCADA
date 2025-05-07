import { useState, useEffect } from "preact/hooks";
import Tabs from "@components/Tabs";
import Loading from "@components/Loading";
import Wifi from "@pages/Wifi.jsx";

export default function Admin() {
  const [Content, setContent] = useState(() => Wifi);
  const [isLoading, setIsLoading] = useState(false); // Estado para manejar el loading
  const [data, setData] = useState({});

  useEffect(() => {
    setIsLoading(true);
    fetch("/api/config")
      .then((response) => response.json())
      .then((response) => {
        setData({ view_password: false, dhcp: true, ...response });
      })
      .finally(() => setIsLoading(false));
  }, []);

  const onSaveForm = async (e) => {
    try {
      setIsLoading(true);
      const response = await fetch("/api/config", {
        method: "POST",
        body: JSON.stringify(data),
        headers: { "Content-type": "application/json; charset=UTF-8" },
      });
      if (!response.ok) {
        throw new Error("Network response was not ok");
      }
      const resData = await response.json();
      if (resData.error) {
        console.error("Error:", resData.error);
        return;
      }
    } catch (error) {
      console.error("Error fetching data:", error);
    }
    setIsLoading(false);
  };

  const onTabWifi = async (tab) => {
    setIsLoading(true); // Activar loading
    setContent(() => null);
    let mod = null; // Reiniciar el módulo
    switch (tab) {
      case "Wifi":
        setContent(() => Wifi);
        break;
      case "Device":
        mod = await import("@pages/Device.jsx");
        setContent(() => mod.default || mod);
        break;
      case "Sensors":
        mod = await import("@pages/Sensors.jsx");
        setContent(() => mod.default || mod);
        break;
    }
    setIsLoading(false); // Desactivar loading
  };

  return (
    <Tabs tabs={["Wifi", "Device", "Sensors"]} onClick={onTabWifi}>
      {isLoading && <Loading />}
      {Content && (
        <Content
          formData={data}
          setFormData={setData}
          onSaveForm={onSaveForm}
          isLoading={(value) => setIsLoading(value)}
        />
      )}
    </Tabs>
  );
}
