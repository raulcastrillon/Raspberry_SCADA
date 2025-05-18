import "./styles.css";

export default function Table({ columns, children, ...props }) {
  return (
    <table {...props}>
      <thead>
        <tr>
          {columns.map((header, index) => (
            <th key={index}>{header}</th>
          ))}
        </tr>
      </thead>
      <tbody>
        {children.map((row, i) => (
          <tr key={i}>
            {row.map((column, j) => (
              <td key={j}>{column}</td>
            ))}
          </tr>
        ))}
      </tbody>
    </table>
  );
}
