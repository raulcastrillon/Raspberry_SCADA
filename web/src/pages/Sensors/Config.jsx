import { useState } from "preact/hooks";
import TextField from "@components/TextField";
import Stack from "@components/Stack";
import Button from "@components/Button";
import Modal from "@components/Modal";
import CheckboxField from "@components/CheckboxField";
import Label from "@components/Label";
import Modbus from "./Modbus";
import Digital from "./Digital";
import Bluetooth from "./Bluetooth";
import Scaling from "./Scaling";
import Level from "./Level";

export const SLOTS = [
  "I/O Analog",
  "I/O Digital",
  "Temperature",
  "Temperature/Humidity",
  "Modbus",
  "Pt 100",
  "Level",
  "BlueTooth",
];

export default function Config({
  index,
  records: oldRecords,
  onClose,
  onSaveForm,
}) {
  const [records, setRecords] = useState(() => {
    if (oldRecords[index]) {
      return oldRecords;
    }
    const newRecords = [...oldRecords];
    newRecords.push({
      type: 1,
      slot: 0,
      channel: newRecords.length,
      label: "",
      alarmt: 0,
      alarmh: 0,
      alarml: 0,
      gain: 0,
      offset: 0,
      min_input: 0,
      max_input: 1,
      min_scale: 0,
      max_scale: 1,
      params: "",
    });
    return newRecords;
  });

  const handleInputChange = (index, field, value) => {
    let newRecords = [...records];
    if (field === "position") {
      // Obtener la nueva posición y limitarla al rango válido
      let newPosition = Math.max(0, Math.min(newRecords.length - 1, value));
      // Remover el item de su posición actual
      const [movedItem] = newRecords.splice(index, 1);
      // Insertar el item en la nueva posición
      newRecords.splice(newPosition, 0, movedItem);
      // Reasignar la propiedad position a todos los items
      newRecords = newRecords.map((item, idx) => ({ ...item, position: idx }));
    } else {
      newRecords[index][field] = value;
      if (field === "slot") {
        newRecords[index].params = "";
        if (parseInt(value) == 1) {
          newRecords[index].type = 1;
        } else {
          newRecords[index].type = 2;
        }
      }
    }
    setRecords(newRecords);
  };

  return (
    <Modal
      onClose={onClose}
      actions={
        <>
          <div style={{ flexGrow: 1 }} />
          <Button onClick={() => onSaveForm(records)} label="Aceptar" />
          <Button
            onClick={onClose}
            label="Close"
            variant="secondary"
            style={{ marginLeft: 5 }}
          />
        </>
      }
    >
      <Stack style={{ overflow: "auto", flexGrow: 1, padding: 10 }}>
        <TextField
          label="Driver (Slot)"
          name="slot"
          select
          value={records[index].slot || 0}
          onChange={(e) =>
            handleInputChange(index, "slot", parseInt(e.target.value))
          }
          autocomplete="off"
        >
          {SLOTS.map((slot, index) => (
            <option value={index}>{slot}</option>
          ))}
        </TextField>
        <TextField
          type="text"
          label="Channel"
          value={records[index].channel}
          readOnly={parseInt(records[index].slot) !== 4}
        />
        <TextField
          type="text"
          label="Label"
          value={records[index].label}
          onChange={(e) => handleInputChange(index, "label", e.target.value)}
        />
        <TextField
          type="text"
          label="Position"
          value={records[index].position}
          readOnly
          onChange={(e) =>
            handleInputChange(index, "position", parseInt(e.target.value))
          }
        />
        <CheckboxField
          label="Show"
          checked={records[index].show}
          onChange={(e) => handleInputChange(index, "show", e.target.checked)}
        />
        <Label>Alarm</Label>
        <TextField
          type="number"
          label="Time to Alarm (Sec)"
          value={records[index].alarmt}
          onChange={(e) =>
            handleInputChange(index, "alarmt", parseFloat(e.target.value))
          }
        />
        {parseInt(records[index].slot) === 1 ? (
          <>
            <Digital
              index={index}
              value={records[index].params}
              onChange={(value) => handleInputChange(index, "params", value)}
            />
            <CheckboxField
              label="Alarm High"
              checked={records[index].alarmh === 1}
              onChange={(e) =>
                handleInputChange(index, "alarmh", e.target.checked ? 1 : 0)
              }
            />
            <CheckboxField
              label="Alarm Low"
              checked={records[index].alarml === 1}
              onChange={(e) =>
                handleInputChange(index, "alarml", e.target.checked ? 1 : 0)
              }
            />
          </>
        ) : (
          <>
            <TextField
              type="number"
              label="Alarm High"
              value={records[index].alarmh}
              onChange={(e) =>
                handleInputChange(index, "alarmh", parseFloat(e.target.value))
              }
            />
            <TextField
              type="number"
              label="Alarm Low"
              value={records[index].alarml}
              onChange={(e) =>
                handleInputChange(index, "alarml", parseFloat(e.target.value))
              }
            />
            <CheckboxField
              label="Enable 4-20 mA"
              checked={records[index].func_4_20ma}
              onChange={(e) =>
                handleInputChange(index, "func_4_20ma", e.target.checked)
              }
            />
            <Scaling
              min_input={records[index].min_input}
              max_input={records[index].max_input}
              min_scale={records[index].min_scale}
              max_scale={records[index].max_scale}
              onChangeValue={(field, value) =>
                handleInputChange(index, field, value)
              }
            />
          </>
        )}
        {parseInt(records[index].slot) === 4 && (
          <Modbus
            value={records[index].params}
            onChange={(value) => handleInputChange(index, "params", value)}
          />
        )}

        {parseInt(records[index].slot) === 6 && (
          <Level
            value={records[index].params}
            onChange={(value) => handleInputChange(index, "params", value)}
          />
        )}
        {parseInt(records[index].slot) === 7 && (
          <Bluetooth
            value={records[index].params}
            onChange={(value) => handleInputChange(index, "params", value)}
          />
        )}
      </Stack>
    </Modal>
  );
}
