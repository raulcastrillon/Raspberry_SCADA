export default function useParams(defaults, index, records, setRecords) {
  const value = (p_index) => {
    // slave_addr, starting_addr, register_qty, function, type_data, signed
    //  Obtener parámetros y limpiar vacíos
    let parameters = records[index].params.split(",");
    parameters = parameters.filter((param) => param !== "");

    // Rellenar con valores por defecto si faltan parámetros
    parameters = parameters.concat(defaults.slice(parameters.length));
    return parameters[p_index];
  };

  const setParams = (p_index, value) => {
    // slave_addr, starting_addr, register_qty, function, type_data, signed
    let parameters = records[index].params.split(",");
    //  Obtener parámetros y limpiar vacíos
    parameters = parameters.filter((param) => param !== "");

    // Rellenar con valores por defecto si faltan parámetros
    parameters = parameters.concat(defaults.slice(parameters.length));
    parameters[p_index] = value;
    records[index].params = parameters.join(",");
    setRecords(records);
  };

  return [value, setParams];
}
