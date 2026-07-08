// ── EMS Main JS ──

// ── Dark / Light theme (runs before DOM ready to avoid flash) ──
(function () {
  if (localStorage.getItem('ems-theme') === 'dark') {
    document.documentElement.classList.add('dark-mode-pre');
    document.body && document.body.classList.add('dark-mode');
  }
})();

document.addEventListener('DOMContentLoaded', () => {

  // ── Apply saved theme on load ──
  const savedTheme = localStorage.getItem('ems-theme') || 'light';
  applyTheme(savedTheme, false);

  // ── Theme toggle button ──
  const themeBtn = document.getElementById('themeToggle');
  if (themeBtn) {
    themeBtn.addEventListener('click', () => {
      const current = document.body.classList.contains('dark-mode') ? 'dark' : 'light';
      applyTheme(current === 'dark' ? 'light' : 'dark', true);
    });
  }

  function applyTheme(theme, save) {
    const icon = document.getElementById('themeIcon');
    if (theme === 'dark') {
      document.body.classList.add('dark-mode');
      if (icon) { icon.className = 'bi bi-sun-fill'; }
    } else {
      document.body.classList.remove('dark-mode');
      if (icon) { icon.className = 'bi bi-moon-stars-fill'; }
    }
    if (save) localStorage.setItem('ems-theme', theme);
  }

  // ── Sidebar toggle ──
  const toggleBtn = document.getElementById('sidebarToggle');
  const sidebar   = document.getElementById('sidebar');

  if (toggleBtn && sidebar) {
    toggleBtn.addEventListener('click', () => {
      if (window.innerWidth <= 768) {
        sidebar.classList.toggle('mobile-open');
      } else {
        sidebar.classList.toggle('collapsed');
      }
    });
  }

  // ── Live clock in navbar ──
  const clockEl = document.getElementById('current-time');
  function updateClock() {
    if (!clockEl) return;
    const now = new Date();
    clockEl.textContent = now.toLocaleTimeString('en-IN', {
      hour: '2-digit', minute: '2-digit', second: '2-digit'
    });
  }
  updateClock();
  setInterval(updateClock, 1000);

  // ── Auto-dismiss alerts after 5s ──
  document.querySelectorAll('.alert.alert-dismissible').forEach(alert => {
    setTimeout(() => {
      const bsAlert = bootstrap.Alert.getOrCreateInstance(alert);
      if (bsAlert) bsAlert.close();
    }, 5000);
  });

  // ── Confirm before form submit for delete/deactivate ──
  document.querySelectorAll('[data-confirm]').forEach(el => {
    el.addEventListener('click', e => {
      if (!confirm(el.dataset.confirm)) e.preventDefault();
    });
  });

  // ── Table row highlight on click ──
  document.querySelectorAll('tbody tr').forEach(row => {
    row.style.cursor = 'default';
  });

  // ── Salary formatting while typing ──
  const salaryInputs = document.querySelectorAll('input[name="salary"]');
  salaryInputs.forEach(input => {
    input.addEventListener('blur', () => {
      const val = parseFloat(input.value);
      if (!isNaN(val)) input.value = Math.max(0, val).toFixed(0);
    });
  });

});
