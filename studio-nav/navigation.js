// The links and native disclosure also work without JavaScript.
(() => {
  const menu = document.querySelector('.studio-actions details');
  function dismiss(event) {
    if (!menu.contains(event.target) || event.target.closest('a')) menu.open = false;
  }
  document.addEventListener('click', dismiss);
  document.addEventListener('focusin', dismiss);
  document.addEventListener('keydown', event => {
    if (menu.open && event.key === 'Escape') {
      menu.open = false;
      menu.querySelector('summary').focus();
    }
  });
})();
