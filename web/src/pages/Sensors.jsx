import Button from "@components/Button";
import Table from "@components/Table";
import Label from "@components/Label";

export default function Sensors({ formData, setFormData, onSaveForm }) {
  const handleInputChange = (index, field, value) => {
    const updatedRecords = [...(formData.records || [])];
    updatedRecords[index][field] = value;
    setFormData({ ...formData, records: updatedRecords });
  };

  return (
    <>
      <Label>Configuration</Label>
      <Table
        columns={[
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
        {(formData.records || []).map((record, index) => [
          record.channel,
          <input
            type="text"
            value={record.label}
            onChange={(e) => handleInputChange(index, "label", e.target.value)}
            style={{ width: "60px" }}
          />,
          <input
            type="number"
            value={record.alarmt}
            onChange={(e) => handleInputChange(index, "alarmt", e.target.value)}
            style={{ width: "60px" }}
          />,
          <input
            type="number"
            value={record.alarmh}
            onChange={(e) => handleInputChange(index, "alarmh", e.target.value)}
            style={{ width: "60px" }}
          />,
          <input
            type="number"
            value={record.alarml}
            onChange={(e) => handleInputChange(index, "alarml", e.target.value)}
            style={{ width: "60px" }}
          />,
          <input
            type="number"
            value={record.gain}
            onChange={(e) => handleInputChange(index, "gain", e.target.value)}
            style={{ width: "60px" }}
          />,
          <input
            type="number"
            value={record.offset}
            onChange={(e) => handleInputChange(index, "offset", e.target.value)}
            style={{ width: "60px" }}
          />,
          <input
            type="text"
            value={record.params}
            onChange={(e) => handleInputChange(index, "params", e.target.value)}
            style={{ width: "60px" }}
          />,
        ])}
      </Table>
      <Button onClick={onSaveForm} label="Aceptar" />
    </>
  );
}
