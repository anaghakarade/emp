/**
 * EMP (Examination Management Portal) - UI Enhancements & Micro-interactions
 */

document.addEventListener('DOMContentLoaded', () => {
  // Auto-dismiss alerts after 5 seconds with a smooth fade
  const alerts = document.querySelectorAll('.alert:not(.alert-permanent)');
  alerts.forEach(alert => {
    setTimeout(() => {
      try {
        const bsAlert = bootstrap.Alert.getOrCreateInstance(alert);
        if (bsAlert) bsAlert.close();
      } catch (e) {
        alert.style.opacity = '0';
        setTimeout(() => alert.remove(), 300);
      }
    }, 5000);
  });

  // Highlight active navbar item based on current URL path
  const currentPath = window.location.pathname;
  const navLinks = document.querySelectorAll('#main-navbar .nav-link');
  navLinks.forEach(link => {
    const href = link.getAttribute('href');
    if (href && currentPath === href) {
      link.classList.add('active');
    }
  });

  // Setup 1-click test credential fill buttons if present
  const quickFillBtns = document.querySelectorAll('[data-demo-role]');
  quickFillBtns.forEach(btn => {
    btn.addEventListener('click', (e) => {
      e.preventDefault();
      const usernameInput = document.getElementById('username') || document.getElementById('reg-username');
      const passwordInput = document.getElementById('password') || document.getElementById('reg-password');
      if (usernameInput && passwordInput) {
        usernameInput.value = btn.getAttribute('data-demo-user');
        passwordInput.value = btn.getAttribute('data-demo-pass');
        // Visual feedback
        btn.classList.add('btn-dark');
        setTimeout(() => btn.classList.remove('btn-dark'), 300);
      }
    });
  });
});
