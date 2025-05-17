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
  const [records, setRecords] = useState(() => {
    return [...(formData.records || [])].sort((a, b) => {
      if (a.slot !== b.slot) {
        return a.slot - b.slot; // ordena por slot primero
      }
      return a.channel - b.channel; // si el slot es igual, ordena por channel
    });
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
          "Driver",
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
          <div style={{ display: "flex", minWidth: 120, maxWidth: 120 }}>
            <Button label="Edit" onClick={() => handleEditRecord(r_index)} />
            <Button
              label="Delete"
              onClick={() => handleDeleteRecord(r_index)}
              style={{ marginLeft: 5 }}
              variant="secondary"
            />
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
    </>
  );
}
