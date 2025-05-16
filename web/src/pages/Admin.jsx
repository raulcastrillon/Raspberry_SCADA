import { useState, useEffect } from "preact/hooks";
import Tabs from "@components/Tabs";
import Loading from "@components/Loading";
import Internet from "@pages/Internet";

export default function Admin() {
  const [Content, setContent] = useState(() => Internet);
  const [isLoading, setIsLoading] = useState(false); // Estado para manejar el loading
  const [data, setData] = useState({});

  useEffect(() => {
    setIsLoading(true);
    fetch("/api/config")
      .then((response) => response.json())
      .then((response) => {
        setData({
          view_password: false,
          dhcp: true,
          ...response,
        });
      })
      .finally(() => setIsLoading(false));
  }, []);

  const onSaveForm = async (newData) => {
    try {
      setIsLoading(true);
      console.log(newData);
      const response = await fetch("/api/config", {
        method: "POST",
        body: JSON.stringify(newData),
        headers: { "Content-type": "application/json; charset=UTF-8" },
      });
      const resData = await response.json();
      if (!response.ok) {
        console.error("Error:", resData);
        alert(`Error: ${resData.detail}`);
        setIsLoading(false);
        return;
      } else {
        alert("Data saved successfully");
      }
    } catch (error) {
      alert(`Error: ${error}`);
    }
    setIsLoading(false);
  };

  const onTabWifi = async (tab) => {
    setIsLoading(true); // Activar loading
    setContent(() => null);
    let mod = null; // Reiniciar el módulo
    switch (tab) {
      case "Internet":
        setContent(() => Internet);
        break;
      case "Device":
        mod = await import("@pages/Device");
        setContent(() => mod.default || mod);
        break;
      case "Sensors":
        mod = await import("@pages/Sensors");
        setContent(() => mod.default || mod);
        break;
    }
    setIsLoading(false); // Desactivar loading
  };

  return (
    <Tabs tabs={["Internet", "Device", "Sensors"]} onClick={onTabWifi}>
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
