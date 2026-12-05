document.addEventListener('DOMContentLoaded', function () {
  // Only auto-dismiss temporary dismissible flash messages (not static page alerts like video policy or out of stock)
  document.querySelectorAll('.alert.alert-dismissible').forEach(function (alert) {
    setTimeout(function () {
      alert.classList.remove('show');
      setTimeout(function () { 
        if (alert && alert.parentNode) {
          alert.remove(); 
        }
      }, 400);
    }, 4500);
  });
});
