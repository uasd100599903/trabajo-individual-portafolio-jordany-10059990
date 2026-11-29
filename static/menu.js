// Menú dinámico: se arma leyendo menu.json (ejercicio de menú dinámico)
const lista = document.getElementById('lista-menu');
const actual = location.pathname;

function crearOpcion(opcion) {
  const li = document.createElement('li');
  const enlace = document.createElement('a');
  enlace.href = opcion.enlace;
  enlace.textContent = (opcion.icono ? opcion.icono + ' ' : '') + (opcion.act ? 'Act ' + opcion.act + ': ' : '') + opcion.nombre;
  li.appendChild(enlace);
  if (opcion.enlace.startsWith('http')) { enlace.target = '_blank'; enlace.rel = 'noopener'; }
  if (opcion.enlace === actual) li.classList.add('activo');
  if (opcion.hijos && opcion.hijos.length > 0) {
    enlace.textContent += ' ▾';
    const sub = document.createElement('ul');
    opcion.hijos.forEach(h => sub.appendChild(crearOpcion(h)));
    li.appendChild(sub);
    if (sub.querySelector('.activo')) li.classList.add('abierto');
    enlace.onclick = function (e) { e.preventDefault(); li.classList.toggle('abierto'); };
  }
  return li;
}

function hojas(opciones, salida) {
  opciones.forEach(o => { if (o.hijos) hojas(o.hijos, salida); else if (o.act) salida.push(o); });
  return salida;
}

const ETIQUETAS = { pdf: 'Documento PDF', web: 'Página Web', interno: 'Sistema interno', app: 'Aplicación web' };

fetch('/static/menu.json')
  .then(r => r.json())
  .then(datos => {
    datos.menu.forEach(o => lista.appendChild(crearOpcion(o)));
    const tarjetas = document.getElementById('tarjetas');
    if (tarjetas) {
      hojas(datos.menu, []).sort((a, b) => a.act - b.act).forEach(o => {
        const a = document.createElement('a');
        a.className = 'tarjeta ' + o.tipo;
        a.href = o.enlace;
        const t = document.createElement('b'); t.textContent = o.icono + ' Act ' + o.act + ': ' + o.nombre;
        const s = document.createElement('small'); s.textContent = ETIQUETAS[o.tipo];
        a.append(t, s);
        tarjetas.appendChild(a);
      });
    }
  })
  .catch(() => { lista.textContent = 'No se pudo cargar el menú.'; });
