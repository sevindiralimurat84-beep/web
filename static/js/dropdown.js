/**
 * Genel Dropdown Bileşeni
 * Kullanım: <div class="dropdown-wrapper"><button class="dropdown-btn" data-dropdown="dropdownId">...</button><div class="dropdown-content" id="dropdownId">...</div></div>
 */

(function() {
  'use strict';
  
  // Dropdown toggle fonksiyonu
  function toggleDropdown(btn) {
    const dropdownId = btn.getAttribute('data-dropdown');
    let dropdown;
    
    if (!dropdownId) {
      // Eğer data-dropdown yoksa, bir sonraki kardeş elementi dropdown olarak kabul et
      dropdown = btn.nextElementSibling;
      if (dropdown && dropdown.classList.contains('dropdown-content')) {
        dropdown.classList.toggle('show');
      } else {
        return;
      }
    } else {
      dropdown = document.getElementById(dropdownId);
      if (dropdown) {
        dropdown.classList.toggle('show');
      } else {
        return;
      }
    }
    
    // Chevron ikonunu döndür
    const chevron = btn.querySelector('.bi-chevron-down, .bi-chevron-up');
    if (chevron) {
      if (dropdown.classList.contains('show')) {
        chevron.classList.remove('bi-chevron-down');
        chevron.classList.add('bi-chevron-up');
      } else {
        chevron.classList.remove('bi-chevron-up');
        chevron.classList.add('bi-chevron-down');
      }
    }
    
    // Table row'u bul ve dropdown açık/kapalı durumuna göre class ekle/çıkar
    const row = btn.closest('tr.course-row');
    if (row) {
      if (dropdown.classList.contains('show')) {
        row.classList.add('dropdown-open');
        // Alttaki satırı bul ve margin ekle
        const nextRow = row.nextElementSibling;
        if (nextRow) {
          nextRow.style.marginTop = '180px';
          nextRow.style.transition = 'margin-top 0.3s ease';
        }
      } else {
        row.classList.remove('dropdown-open');
        // Alttaki satırın margin'ini kaldır
        const nextRow = row.nextElementSibling;
        if (nextRow) {
          nextRow.style.marginTop = '';
        }
      }
    }
  }
  
  // Sayfa yüklendiğinde dropdown'ları başlat
  function initDropdowns() {
    // Tüm dropdown butonlarına event listener ekle
    document.querySelectorAll('.dropdown-btn').forEach(function(btn) {
      // Table içindeki dropdown'ları atla (teacher_panel.html'deki özel kod handle edecek)
      if (btn.closest('.table') || btn.closest('tr.course-row')) {
        return;
      }
      
      // Eğer zaten event listener eklenmişse, tekrar ekleme
      if (btn.dataset.dropdownInitialized === 'true') {
        return;
      }
      btn.dataset.dropdownInitialized = 'true';
      btn.addEventListener('click', function(e) {
        e.preventDefault();
        e.stopPropagation();
        toggleDropdown(this);
      });
    });
  }
  
  // Sayfa yüklendiğinde dropdown'ları başlat
  function startDropdowns() {
    if (document.readyState === 'loading') {
      document.addEventListener('DOMContentLoaded', function() {
        initDropdowns();
      });
    } else {
      // DOMContentLoaded zaten geçmişse hemen çalıştır
      initDropdowns();
    }
  }
  
  // İlk yükleme
  startDropdowns();
  
  // Dinamik içerik için MutationObserver ekle (table içindeki dropdown'lar için)
  if (typeof MutationObserver !== 'undefined') {
    const observer = new MutationObserver(function(mutations) {
      let shouldReinit = false;
      mutations.forEach(function(mutation) {
        if (mutation.addedNodes.length > 0) {
          mutation.addedNodes.forEach(function(node) {
            if (node.nodeType === 1) {
              // Yeni dropdown butonları eklenmişse
              if (node.classList && node.classList.contains('dropdown-btn')) {
                shouldReinit = true;
              }
              // Yeni dropdown butonları içeren elementler eklenmişse
              if (node.querySelector && node.querySelector('.dropdown-btn')) {
                shouldReinit = true;
              }
            }
          });
        }
      });
      if (shouldReinit) {
        // Sadece yeni eklenen butonları başlat
        document.querySelectorAll('.dropdown-btn:not([data-dropdown-initialized="true"])').forEach(function(btn) {
          // Table içindeki dropdown'ları atla
          if (btn.closest('.table') || btn.closest('tr.course-row')) {
            return;
          }
          
          btn.dataset.dropdownInitialized = 'true';
          btn.addEventListener('click', function(e) {
            e.preventDefault();
            e.stopPropagation();
            toggleDropdown(this);
          });
        });
      }
    });
    
    observer.observe(document.body, {
      childList: true,
      subtree: true
    });
  }
  
  // Dışarı tıklandığında dropdown'ları kapat
  document.addEventListener('click', function(event) {
    const dropdowns = document.querySelectorAll('.dropdown-content.show');
    dropdowns.forEach(function(dropdown) {
      const wrapper = dropdown.closest('.dropdown-wrapper');
      if (wrapper && !wrapper.contains(event.target)) {
        dropdown.classList.remove('show');
        // Chevron ikonunu düzelt
        const btn = wrapper.querySelector('.dropdown-btn');
        if (btn) {
          const chevron = btn.querySelector('.bi-chevron-up');
          if (chevron) {
            chevron.classList.remove('bi-chevron-up');
            chevron.classList.add('bi-chevron-down');
          }
          // Table row'dan dropdown-open class'ını kaldır
          const row = btn.closest('tr.course-row');
          if (row) {
            row.classList.remove('dropdown-open');
            const nextRow = row.nextElementSibling;
            if (nextRow) {
              nextRow.style.marginTop = '';
            }
          }
        }
      }
    });
  });
  
  // ESC tuşu ile dropdown'ları kapat
  document.addEventListener('keydown', function(e) {
    if (e.key === 'Escape') {
      document.querySelectorAll('.dropdown-content.show').forEach(function(dropdown) {
        dropdown.classList.remove('show');
        const wrapper = dropdown.closest('.dropdown-wrapper');
        if (wrapper) {
          const btn = wrapper.querySelector('.dropdown-btn');
          if (btn) {
            const chevron = btn.querySelector('.bi-chevron-up');
            if (chevron) {
              chevron.classList.remove('bi-chevron-up');
              chevron.classList.add('bi-chevron-down');
            }
            // Table row'dan dropdown-open class'ını kaldır
            const row = btn.closest('tr.course-row');
            if (row) {
              row.classList.remove('dropdown-open');
              const nextRow = row.nextElementSibling;
              if (nextRow) {
                nextRow.style.marginTop = '';
              }
            }
          }
        }
      });
    }
  });
  
  // Global fonksiyon olarak export et
  window.toggleDropdown = toggleDropdown;
  window.initDropdowns = initDropdowns;
})();
