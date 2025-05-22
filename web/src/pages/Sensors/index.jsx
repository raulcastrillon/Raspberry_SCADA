import { useState } from "preact/hooks";
import Table from "@components/Table";
import Label from "@components/Label";
import Button from "@components/Button";
import { SLOTS } from "./Config";

export default function Sensors({
  formData,
  setFormData,
  onSaveForm,
  isLoading,
}) {
  const [index, setIndex] = useState(null);
  const [Config, setConfig] = useState(null);
  const [Counter, setCounter] = useState(null);
  const [records, setRecords] = useState(() => {
    return [...(formData.records || [])].sort(
      (a, b) => a.position - b.position
    );
  });

  const handleEditRecord = async (index) => {
    isLoading(true);
    setIndex(() => index);
    const mod = await import("@pages/Sensors/Config");
    setConfig(() => mod.default || mod);
    isLoading(false);
  };

  const handleDeleteRecord = async (index) => {
    const newRecords = [...records];
    newRecords.splice(index, 1);
    setRecords(newRecords);
    setFormData((preview) => ({ ...preview, records: newRecords }));
    onSaveForm({ ...formData, records: newRecords });
  };

  const onSaveFormWrapper = (newRecords) => {
    setConfig(null);
    setRecords(newRecords);
    setFormData((preview) => ({ ...preview, records: newRecords }));
    onSaveForm({ ...formData, records: newRecords });
  };

  const handleMoveDown = (fromIndex, toIndex) => {
    let newRecords = [...records];

    let newPosition = Math.max(0, Math.min(newRecords.length - 1, toIndex));
    // Remover el item de su posición actual
    const [movedItem] = newRecords.splice(fromIndex, 1);
    // Insertar el item en la nueva posición
    newRecords.splice(newPosition, 0, movedItem);
    // Reasignar la propiedad position a todos los items
    newRecords = newRecords.map((item, idx) => ({ ...item, position: idx }));
    setRecords(newRecords);
    onSaveForm({ ...formData, records: newRecords });
  };

  const handleCounterConfig = async (index) => {
    isLoading(true);
    setIndex(() => index);
    const mod = await import("@pages/Sensors/CounterConfig");
    setCounter(() => mod.default || mod);
    isLoading(false);
  };

  return (
    <>
      <Label>Configuration</Label>
      <Button
        label="+"
        onClick={() => handleEditRecord(records.length)}
        variant="secondary"
      />
      <Table
        columns={[
          "Action",
          "Driver (Slot)",
          "Channel",
          "Label",
          "Time to Alarm (s)",
          "Alarm High",
          "Alarm Low",
          "Gain",
          "Offset",
          "Params",
        ]}
      >
        {records.map((record, r_index) => [
          <div style={{ display: "flex", minWidth: 210, maxWidth: 210 }}>
            <Button label="✏️" onClick={() => handleEditRecord(r_index)} />
            <Button
              label="X"
              onClick={() => handleDeleteRecord(r_index)}
              style={{ marginLeft: 5 }}
              variant="secondary"
            />
            <Button
              label="↑"
              onClick={() => handleMoveDown(r_index, r_index - 1)}
              style={{ marginLeft: 8 }}
              variant="secondary"
              disabled={r_index === 0}
            />
            <Button
              label="↓"
              onClick={() => handleMoveDown(r_index, r_index + 1)}
              style={{ marginLeft: 4 }}
              variant="secondary"
              disabled={r_index === records.length - 1}
            />
            {parseInt(record.slot) === 1 &&
              parseInt(record.params.split(",")[0] || 0) === 1 && (
                <Button
                  label="*"
                  onClick={() => handleCounterConfig(r_index)}
                  style={{ marginLeft: 4 }}
                  variant="secondary"
                />
              )}
          </div>,
          SLOTS[parseInt(record.slot)],
          record.channel,
          record.label,
          record.alarmt,
          record.alarmh,
          record.alarml,
          record.gain,
          record.offset,
          record.params,
        ])}
      </Table>
      {Config && (
        <Config
          index={index}
          onClose={() => setConfig(null)}
          records={records}
          onSaveForm={onSaveFormWrapper}
          isLoading={(value) => isLoading(value)}
        />
      )}
      {Counter && (
        <Counter
          isLoading={isLoading}
          channel={records[index].channel}
          onClose={() => setCounter(null)}
        />
      )}
    </>
  );
}
