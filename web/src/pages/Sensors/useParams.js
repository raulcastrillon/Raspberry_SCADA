import { useMemo } from "preact/hooks";

export default function useParams(defaults, valueInput, onChange) {
  const value = useMemo(() => {
    // slave_addr, starting_addr, register_qty, function, type_data, signed
    //  Obtener parámetros y limpiar vacíos
    let parameters = valueInput.split(",");
    parameters = parameters.filter((param) => param !== "");

    // Rellenar con valores por defecto si faltan parámetros
    parameters = parameters.concat(defaults.slice(parameters.length));
    if (parameters.join(",") !== valueInput) onChange(parameters.join(","));
    return parameters;
  }, [valueInput]);

  const setValue = (p_index, value) => {
    // slave_addr, starting_addr, register_qty, function, type_data, signed
    let parameters = valueInput.split(",");
    //  Obtener parámetros y limpiar vacíos
    parameters = parameters.filter((param) => param !== "");

    // Rellenar con valores por defecto si faltan parámetros
    parameters = parameters.concat(defaults.slice(parameters.length));
    if (Array.isArray(p_index)) {
      console.log("p_index", p_index);
      console.log("value", value);
      p_index.forEach((item, index) => {
        parameters[item] = value[index];
      });
    } else {
      parameters[p_index] = value != null ? String(value) : "";
    }
    console.log("parameters", parameters);
    onChange(parameters.join(","));
  };

  return [value, setValue];
}
