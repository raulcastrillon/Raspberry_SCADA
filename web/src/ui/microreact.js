/**
 * Crea un elemento del DOM virtual.
 * @param {string|function} type - El tipo de elemento o un componente funcional.
 * @param {Object} [props] - Las propiedades/atributos del elemento.
 * @param {...any} children - Los hijos del elemento.
 * @returns {Object} Un nodo del DOM virtual.
 */
export function createElement(type, props, ...children) {
  return { type, props: props || {}, children };
}

/**
 * Renderiza un nodo del DOM virtual en un contenedor del DOM real.
 * @param {Object} vnode - El nodo del DOM virtual a renderizar.
 * @param {HTMLElement} container - El contenedor del DOM donde se renderizará.
 */
export function render(vnode, container) {
  container.innerHTML = ""; // Limpia el contenedor
  const renderedNode = _render(vnode);
  if (renderedNode) {
    container.appendChild(renderedNode); // Agrega el nodo renderizado
  }
}

/**
 * Función interna para renderizar recursivamente un nodo del DOM virtual.
 * @param {Object|string|number|null|boolean} vnode - El nodo del DOM virtual a renderizar.
 * @returns {Node} El nodo del DOM renderizado.
 */
function _render(vnode) {
  if (vnode == null || typeof vnode === "boolean") {
    return document.createTextNode(""); // Renderiza un nodo de texto vacío para nodos inválidos
  }

  if (typeof vnode === "string" || typeof vnode === "number") {
    return document.createTextNode(vnode);
  }

  if (Array.isArray(vnode)) {
    // Si el vnode es un array, renderiza cada elemento y devuelve un DocumentFragment
    const fragment = document.createDocumentFragment();
    vnode.map(_render).forEach((child) => fragment.appendChild(child));
    return fragment;
  }

  if (typeof vnode.type === "function") {
    const component = vnode.type({ ...vnode.props, children: vnode.children });
    if (component && typeof component === "object") {
      return _render(component);
    }
    return document.createTextNode(""); // Renderiza vacío si el componente es inválido
  }

  const el = document.createElement(vnode.type);

  for (const [key, value] of Object.entries(vnode.props || {})) {
    if (key.startsWith("on")) {
      el.addEventListener(key.slice(2).toLowerCase(), value);
    } else {
      el.setAttribute(key, value);
    }
  }

  vnode.children = vnode.children || []; // Asegura que children siempre sea un array
  vnode.children.map(_render).forEach((child) => el.appendChild(child));

  return el;
}

let hooks = [];
let currentHook = 0;

/**
 * Hook para manejar el estado en componentes funcionales.
 * @param {any} initialValue - El valor inicial del estado.
 * @returns {[any, function]} El estado actual y una función para actualizarlo.
 */
export function useState(initialValue) {
  const hookIndex = currentHook;
  hooks[hookIndex] = hooks[hookIndex] || initialValue;

  const setState = (newValue) => {
    hooks[hookIndex] = newValue;
    currentHook = 0;
    rerender();
  };

  currentHook++;
  return [hooks[hookIndex], setState];
}

let rerender = () => {};

/**
 * Establece la función de re-renderizado que se llamará cuando el estado se actualice.
 * @param {function} fn - La función de re-renderizado.
 */
export function setRerender(fn) {
  rerender = fn;
  rerender(); // Llama a la función de re-renderizado inmediatamente
}

/**
 * Un componente especial que renderiza sus hijos sin agregar elementos adicionales al DOM.
 * @param {Object} props - Las propiedades del fragmento.
 * @param {Array} props.children - Los hijos a renderizar.
 * @returns {Array} Los nodos hijos.
 */
export function Fragment({ children }) {
  if (!Array.isArray(children)) {
    return [children]; // Asegura que children sea un array
  }
  return children;
}

// Al final del archivo, exportamos todo como React
export default {
  createElement,
  render,
  useState,
  setRerender,
  Fragment,
};
