import { useState } from "preact/hooks";
import TextField from "@components/TextField";
import Modal from "@components/Modal";
import Stack from "@components/Stack";
import Button from "@components/Button";
import Label from "@components/Label";

export default function CounterConfig({ channel, onClose }) {
  const [value, setValue] = useState("");
  const [loading, setIsLoading] = useState(false);

  const handleChangeCounter = async () => {
    try {
      setIsLoading(true);
      const controller = new AbortController();
      const timeoutId = setTimeout(() => controller.abort(), 20000);
      const response = await fetch("/api/counter", {
        method: "POST",
        body: JSON.stringify({
          channel: parseInt(channel),
          value: parseInt(value || 0),
        }),
        headers: {
          "Content-Type": "application/json",
        },
        signal: controller.signal,
      });
      const data = await response.json();
      setIsLoading(false);
      clearTimeout(timeoutId); // Limpiar el timeout si la respuesta llega a tiempo
      if (!response.ok) {
        alert("Error: " + data.detail);
        return;
      }
      onClose();
    } catch (error) {
      alert("Error: " + error.message);
    }
  };

  return (
    <Modal
      onClose={onClose}
      actions={
        !loading && (
          <>
            <div style={{ flexGrow: 1 }} />
            <Button onClick={handleChangeCounter} label="Aceptar" />
            <Button
              onClick={onClose}
              label="Close"
              variant="secondary"
              style={{ marginLeft: 5 }}
            />
          </>
        )
      }
    >
      <Stack style={{ overflow: "auto", flexGrow: 1, padding: 10 }}>
        <Label>{`Channel: ${channel}`}</Label>
        <TextField
          type="number"
          label="Value"
          value={value}
          onChange={(e) => setValue(e.target.value)}
        />
      </Stack>
    </Modal>
  );
}
