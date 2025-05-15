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
      source: 0,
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
    const newRecords = [...records];
    newRecords[index][field] = value;
    if (field === "source") {
      newRecords[index].params = "";
    }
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
          value={records[index].type || 1}
          onChange={(e) =>
            handleInputChange(index, "type", parseInt(e.target.value))
          }
          autocomplete="off"
        >
          <option key={1} value={1}>
            Digital
          </option>
          <option key={2} value={2}>
            Analog
          </option>
        </TextField>
        <TextField
          label="Source"
          name="source"
          select
          value={records[index].source}
          onChange={(e) =>
            handleInputChange(index, "source", parseInt(e.target.value))
          }
          autocomplete="off"
        >
          <option key={0} value={0}>
            Local
          </option>
          <option key={1} value={1}>
            Modbus
          </option>
          <option key={2} value={2}>
            Bluetooth
          </option>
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
        <Label>Alarm</Label>
        <TextField
          type="number"
          label="Time to Alarm (s)"
          value={records[index].alarmt}
          onChange={(e) =>
            handleInputChange(index, "alarmt", parseFloat(e.target.value))
          }
        />
        {parseInt(records[index].type) === 1 ? (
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
        {parseInt(records[index].source) === 1 && (
          <Modbus
            value={records[index].params}
            onChange={(value) => handleInputChange(index, "params", value)}
          />
        )}
        {parseInt(records[index].source) === 2 && (
          <Bluetooth
            value={records[index].params}
            onChange={(value) => handleInputChange(index, "params", value)}
          />
        )}
      </Stack>
    </Modal>
  );
}
