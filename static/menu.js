// Mejora el formulario del menú: botones +/- y total al momento.
// Sin JavaScript el pedido funciona igual; el total definitivo lo calcula el servidor.
const form = document.getElementById('pedido');
const entradas = [...form.querySelectorAll('input[data-centavos]')];
const total = document.getElementById('total');
const totalBs = document.getElementById('total-bs');
const tasa = Number(form.dataset.tasa || 0);
const enviar = form.querySelector('.barra button');

const cantidad = (entrada) => Math.max(0, parseInt(entrada.value, 10) || 0);

function actualizarTotal() {
  const centavos = entradas.reduce((suma, e) => suma + cantidad(e) * Number(e.dataset.centavos), 0);
  total.textContent = `$${(centavos / 100).toFixed(2)}`;
  if (tasa) {
    const bs = (centavos * tasa) / 100;
    totalBs.textContent = `Bs ${bs.toLocaleString('es-VE', {
      minimumFractionDigits: 2, maximumFractionDigits: 2, useGrouping: 'always',
    })}`;
  }
}

form.querySelectorAll('button[data-paso]').forEach((boton) => {
  boton.hidden = false;
  const entrada = boton.parentElement.querySelector('input');
  boton.addEventListener('click', () => {
    const nueva = cantidad(entrada) + Number(boton.dataset.paso);
    entrada.value = Math.min(Number(entrada.max), Math.max(0, nueva));
    actualizarTotal();
  });
});

form.addEventListener('input', actualizarTotal);
// Evita crear dos pedidos con un doble toque.
form.addEventListener('submit', () => { enviar.disabled = true; });
// El navegador puede restaurar la página al volver atrás.
window.addEventListener('pageshow', () => { enviar.disabled = false; actualizarTotal(); });
