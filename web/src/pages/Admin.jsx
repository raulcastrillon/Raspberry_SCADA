import { useState, useEffect } from "preact/hooks";
import Tabs from "@components/Tabs";
import Loading from "@components/Loading";
import Internet from "@pages/Internet";

export default function Admin() {
  const [Content, setContent] = useState(() => Internet);
  const [isLoading, setIsLoading] = useState(false); // Estado para manejar el loading
  const [formData, setFormData] = useState({});

  useEffect(() => {
    setIsLoading(true);
    fetch("/api/config")
      .then((response) => response.json())
      .then((response) => {
        setFormData(() => ({
          view_password: false,
          dhcp: true,
          ...response,
        }));
      })
      .finally(() => setIsLoading(false));
  }, []);

  const onSaveForm = async (newData, index) => {
    try {
      setIsLoading(true);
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
      }
      setFormData((prev) => {
        if (newData.hasOwnProperty("records")) {
          const [record] = newData.records;
          const newRecords = [...prev.records];
          if (index === undefined) {
            newRecords.push(record);
          }
          if (index !== undefined) {
            newRecords[index] = record;
          }
          return { ...prev, records: newRecords };
        } else {
          return { ...prev, ...newData };
        }
      });
    } catch (error) {
      alert(`Error: ${error}`);
    }
    setIsLoading(false);
  };

  const onTabChange = async (tab) => {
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
    <Tabs tabs={["Internet", "Device", "Sensors"]} onClick={onTabChange}>
      {isLoading && <Loading />}
      {Content && (
        <Content
          formData={formData}
          setFormData={setFormData}
          onSaveForm={onSaveForm}
          isLoading={(value) => setIsLoading(value)}
        />
      )}
    </Tabs>
  );
}
