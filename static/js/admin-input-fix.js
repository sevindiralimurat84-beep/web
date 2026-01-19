// Admin panel input alanlarının renklerini düzelt - Dark Mode
(function() {
    'use strict';
    
    function fixSelectColors() {
        // Tüm select elementlerini bul (admin panel ve normal formlar)
        const selects = document.querySelectorAll('select:not([multiple])');
        
        selects.forEach(function(select) {
            const isAdminPanel = select.closest('#content') || 
                                select.closest('#content-main') || 
                                select.closest('.admin-wrapper') || 
                                select.closest('.form-row') || 
                                select.closest('.field-box') ||
                                select.closest('.vSelectField') ||
                                select.closest('.vSelectMultipleField');
            
            // Admin panel için dark mode
            if (isAdminPanel) {
                // Select elementinin rengini zorla beyaz yap
                select.style.setProperty('color', '#ffffff', 'important');
                select.style.setProperty('-webkit-text-fill-color', '#ffffff', 'important');
                select.style.setProperty('text-fill-color', '#ffffff', 'important');
                select.style.setProperty('background-color', '#1a1a1a', 'important');
                
                // Seçili değeri zorla görünür yap
                if (select.selectedIndex >= 0 && select.options[select.selectedIndex]) {
                    const selectedText = select.options[select.selectedIndex].text;
                    // Select'in içindeki text'i görünür yap
                    select.style.setProperty('color', '#ffffff', 'important');
                    select.style.setProperty('-webkit-text-fill-color', '#ffffff', 'important');
                    select.style.setProperty('text-fill-color', '#ffffff', 'important');
                    
                    // Option'ı da seçili olarak işaretle
                    select.options[select.selectedIndex].selected = true;
                }
            } else {
                // Normal formlar için (base.html)
                select.style.setProperty('color', '#333', 'important');
                select.style.setProperty('-webkit-text-fill-color', '#333', 'important');
                select.style.setProperty('background-color', '#ffffff', 'important');
                
                if (select.selectedIndex >= 0 && select.options[select.selectedIndex]) {
                    select.style.setProperty('color', '#333', 'important');
                    select.style.setProperty('-webkit-text-fill-color', '#333', 'important');
                }
            }
            
            // Change event handler - seçim yapıldığında çalışır
            const changeHandler = function() {
                const isAdmin = this.closest('#content') || 
                               this.closest('#content-main') || 
                               this.closest('.admin-wrapper') || 
                               this.closest('.form-row') || 
                               this.closest('.field-box');
                
                if (isAdmin) {
                    // Seçili değeri zorla görünür yap
                    this.style.setProperty('color', '#ffffff', 'important');
                    this.style.setProperty('-webkit-text-fill-color', '#ffffff', 'important');
                    this.style.setProperty('text-fill-color', '#ffffff', 'important');
                    this.style.setProperty('background-color', '#1a1a1a', 'important');
                    
                    // Seçili option'ı kontrol et
                    if (this.selectedIndex >= 0 && this.options[this.selectedIndex]) {
                        this.options[this.selectedIndex].selected = true;
                        // Kısa bir gecikme ile tekrar uygula (tarayıcı render sorunları için)
                        setTimeout(function() {
                            this.style.setProperty('color', '#ffffff', 'important');
                            this.style.setProperty('-webkit-text-fill-color', '#ffffff', 'important');
                        }.bind(this), 10);
                    }
                } else {
                    this.style.setProperty('color', '#333', 'important');
                    this.style.setProperty('-webkit-text-fill-color', '#333', 'important');
                }
            };
            
            // Eğer daha önce eklenmemişse ekle
            if (!select.dataset.fixed) {
                select.addEventListener('change', changeHandler);
                select.addEventListener('click', changeHandler);
                select.addEventListener('focus', changeHandler);
                select.addEventListener('blur', changeHandler);
                select.dataset.fixed = 'true';
            }
        });
    }
    
    function fixInputColors() {
        // Tüm input ve textarea elementlerini bul
        const inputs = document.querySelectorAll('input[type="text"], input[type="email"], input[type="number"], input[type="date"], input[type="time"], input[type="url"], input[type="password"], textarea');
        
        inputs.forEach(function(input) {
            // Dark mode için renkleri ayarla
            input.style.setProperty('background-color', '#1a1a1a', 'important');
            input.style.setProperty('color', '#ffffff', 'important');
        });
        
        // Select'leri de düzelt
        fixSelectColors();
    }
    
    // Sayfa yüklendiğinde çalıştır
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', function() {
            fixInputColors();
            fixSelectColors();
        });
    } else {
        fixInputColors();
        fixSelectColors();
    }
    
    // Dinamik olarak eklenen elementler için MutationObserver kullan
    const observer = new MutationObserver(function(mutations) {
        fixInputColors();
        fixSelectColors();
    });
    
    observer.observe(document.body, {
        childList: true,
        subtree: true
    });
    
    // Form değiştiğinde de çalıştır
    document.addEventListener('change', function(e) {
        if (e.target.tagName === 'SELECT') {
            fixSelectColors();
        }
        fixInputColors();
    });
    
    document.addEventListener('input', fixInputColors);
    
    // Select'ler için özel event listener - seçili değeri sürekli görünür tut
    function maintainSelectVisibility() {
        document.querySelectorAll('select:not([multiple])').forEach(function(select) {
            const isAdmin = select.closest('#content') || 
                           select.closest('#content-main') || 
                           select.closest('.admin-wrapper') || 
                           select.closest('.form-row') || 
                           select.closest('.field-box');
            
            if (isAdmin && select.selectedIndex >= 0) {
                select.style.setProperty('color', '#ffffff', 'important');
                select.style.setProperty('-webkit-text-fill-color', '#ffffff', 'important');
                select.style.setProperty('text-fill-color', '#ffffff', 'important');
                select.style.setProperty('background-color', '#1a1a1a', 'important');
            }
        });
    }
    
    // Periyodik olarak kontrol et (tarayıcı render sorunları için)
    setInterval(maintainSelectVisibility, 500);
    
    document.addEventListener('DOMContentLoaded', function() {
        maintainSelectVisibility();
        
        document.querySelectorAll('select:not([multiple])').forEach(function(select) {
            const isAdmin = select.closest('#content') || 
                           select.closest('#content-main') || 
                           select.closest('.admin-wrapper') || 
                           select.closest('.form-row') || 
                           select.closest('.field-box');
            
            if (isAdmin) {
                select.addEventListener('focus', function() {
                    this.style.setProperty('color', '#ffffff', 'important');
                    this.style.setProperty('-webkit-text-fill-color', '#ffffff', 'important');
                });
                select.addEventListener('blur', function() {
                    this.style.setProperty('color', '#ffffff', 'important');
                    this.style.setProperty('-webkit-text-fill-color', '#ffffff', 'important');
                });
            }
        });
    });
})();


