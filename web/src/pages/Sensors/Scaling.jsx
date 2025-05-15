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

  useEffect(() => {
    // calculate the mx + b for the scaling
    // y = mx + b
    // y = gain * x + offset
    // x = (y - offset) / gain
    // gain = (maxScale - minScale) / (maxInput - minInput)
    // offset = minScale - gain * minInput
    const gain = (max_scale - min_scale) / (max_input - min_input);
    const offset = min_scale - gain * min_input;
    onChangeValue("gain", gain);
    onChangeValue("offset", offset);
  }, [min_input, max_input, min_scale, max_scale]);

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
