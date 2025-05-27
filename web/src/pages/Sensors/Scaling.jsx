import { useEffect, useState } from "preact/hooks";
import TextField from "@components/TextField";
import CheckboxField from "@components/CheckboxField";

export default function Scaling({
  min_input,
  max_input,
  min_scale,
  max_scale,
  onChangeValue,
}) {
  const [show, setShow] = useState(false);

  return (
    <>
      <CheckboxField
        label="Scaling Value"
        checked={show}
        onChange={(e) => setShow(e.target.checked)}
      />
      {show && (
        <>
          <TextField
            type="number"
            label="Min Input"
            value={min_input}
            onChange={(e) =>
              onChangeValue("min_input", parseFloat(e.target.value))
            }
          />
          <TextField
            type="number"
            label="Max Input"
            value={max_input}
            onChange={(e) =>
              onChangeValue("max_input", parseFloat(e.target.value))
            }
          />
          <TextField
            type="number"
            label="Min Scale"
            value={min_scale}
            onChange={(e) =>
              onChangeValue("min_scale", parseFloat(e.target.value))
            }
          />
          <TextField
            type="number"
            label="Max Scale"
            value={max_scale}
            onChange={(e) =>
              onChangeValue("max_scale", parseFloat(e.target.value))
            }
          />
        </>
      )}
    </>
  );
}
