import { useState } from "preact/hooks";
import TextField from "@components/TextField";
import Stack from "@components/Stack";
import Button from "@components/Button";
import Modal from "@components/Modal";
import CheckboxField from "@components/CheckboxField";
import Modbus from "./Modbus";
import Digital from "./Digital";
import Bluetooth from "./Bluetooth";
import Scaling from "./Scaling";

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
      type: 0,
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

  const types = [
    { value: "0", name: "Analoga" },
    { value: "1", name: "Digital" },
    { value: "2", name: "Modbus" },
    { value: "3", name: "Bluetooth" },
  ];

  const handleInputChange = (index, field, value) => {
    const newRecords = [...records];
    newRecords[index][field] = value;
    setRecords(newRecords);
  };

  return (
    <Modal
      onClose={onClose}
      actions={
        <>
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
          label="Type"
          name="type"
          select
          value={records[index].type}
          onChange={(e) =>
            handleInputChange(index, "type", parseFloat(e.target.value))
          }
          autocomplete="off"
        >
          {types.map((item) => (
            <option key={item.value} value={item.value}>
              {item.name}
            </option>
          ))}
        </TextField>
        <TextField
          type="text"
          label="Channel"
          value={records[index].channel}
          readOnly
        />
        <TextField
          type="text"
          label="Label"
          value={records[index].label}
          onChange={(e) => handleInputChange(index, "label", e.target.value)}
        />
        <TextField
          type="number"
          label="Time to Alarm (s)"
          value={records[index].alarmt}
          onChange={(e) =>
            handleInputChange(index, "alarmt", parseFloat(e.target.value))
          }
        />
        {records[index].type === 1 ? (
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
        {records[index].type === 2 && (
          <Modbus
            value={records[index].params}
            onChange={(value) => handleInputChange(index, "params", value)}
          />
        )}
        {records[index].type === 3 && (
          <Bluetooth
            value={records[index].params}
            onChange={(value) => handleInputChange(index, "params", value)}
          />
        )}
      </Stack>
    </Modal>
  );
}
