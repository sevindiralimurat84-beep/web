// Global Input ve Select Görünürlük Düzeltmesi - Tüm Proje İçin
(function() {
    'use strict';
    
    /**
     * Select elementinin seçili değerini görünür yap
     */
    function ensureSelectVisibility(select) {
        if (!select) return;
        
        // Admin panel mi kontrol et
        const isAdminPanel = select.closest('#content') || 
                            select.closest('#content-main') || 
                            select.closest('.admin-wrapper') || 
                            select.closest('.form-row') || 
                            select.closest('.field-box') ||
                            select.closest('.vSelectField') ||
                            select.closest('.vSelectMultipleField');
        
        if (isAdminPanel) {
            // Admin panel için dark theme
            if (!select.disabled) {
                select.style.setProperty('color', '#ffffff', 'important');
                select.style.setProperty('-webkit-text-fill-color', '#ffffff', 'important');
                select.style.setProperty('text-fill-color', '#ffffff', 'important');
                select.style.setProperty('background-color', '#1a1a1a', 'important');
                
                // Seçili option'ı kontrol et ve zorla görünür yap
                if (select.selectedIndex >= 0 && select.options[select.selectedIndex]) {
                    const selectedOption = select.options[select.selectedIndex];
                    if (selectedOption && selectedOption.value) {
                        // Seçili değeri zorla görünür yap
                        select.style.setProperty('color', '#ffffff', 'important');
                        select.style.setProperty('-webkit-text-fill-color', '#ffffff', 'important');
                        select.style.setProperty('text-fill-color', '#ffffff', 'important');
                        // Option'ı seçili olarak işaretle
                        selectedOption.selected = true;
                    }
                }
            }
        } else {
            // Normal formlar için light theme
            if (!select.disabled) {
                select.style.setProperty('color', '#333', 'important');
                select.style.setProperty('-webkit-text-fill-color', '#333', 'important');
                select.style.setProperty('text-fill-color', '#333', 'important');
                select.style.setProperty('background-color', '#ffffff', 'important');
                
                if (select.selectedIndex >= 0 && select.options[select.selectedIndex]) {
                    select.style.setProperty('color', '#333', 'important');
                    select.style.setProperty('-webkit-text-fill-color', '#333', 'important');
                }
            }
        }
    }
    
    /**
     * Input elementinin değerini görünür yap
     */
    function ensureInputVisibility(input) {
        if (!input) return;
        
        // Admin panel mi kontrol et
        const isAdminPanel = input.closest('#content') || 
                            input.closest('#content-main') || 
                            input.closest('.admin-wrapper') || 
                            input.closest('.form-row') || 
                            input.closest('.field-box');
        
        if (isAdminPanel) {
            // Admin panel için dark theme
            if (!input.disabled && !input.readOnly) {
                input.style.setProperty('color', '#ffffff', 'important');
                input.style.setProperty('-webkit-text-fill-color', '#ffffff', 'important');
                input.style.setProperty('background-color', '#1a1a1a', 'important');
            }
        } else {
            // Normal formlar için light theme
            if (!input.disabled && !input.readOnly) {
                input.style.setProperty('color', '#333', 'important');
                input.style.setProperty('-webkit-text-fill-color', '#333', 'important');
                input.style.setProperty('background-color', '#ffffff', 'important');
            }
        }
    }
    
    /**
     * Tüm select elementlerini düzelt
     */
    function fixAllSelects() {
        const selects = document.querySelectorAll('select:not([multiple])');
        selects.forEach(function(select) {
            ensureSelectVisibility(select);
            
            // Event listener'ları ekle (sadece bir kez)
            if (!select.dataset.fixed) {
                const changeHandler = function() {
                    ensureSelectVisibility(this);
                    // Kısa bir gecikme ile tekrar uygula (tarayıcı render sorunları için)
                    setTimeout(function() {
                        ensureSelectVisibility(this);
                    }.bind(this), 50);
                };
                
                select.addEventListener('change', changeHandler);
                select.addEventListener('click', changeHandler);
                select.addEventListener('focus', function() {
                    ensureSelectVisibility(this);
                });
                
                select.addEventListener('blur', function() {
                    ensureSelectVisibility(this);
                });
                
                select.dataset.fixed = 'true';
            }
        });
    }
    
    /**
     * Tüm input elementlerini düzelt
     */
    function fixAllInputs() {
        const inputs = document.querySelectorAll('input[type="text"], input[type="email"], input[type="number"], input[type="date"], input[type="time"], input[type="url"], input[type="password"], input[type="search"], input[type="tel"], textarea');
        inputs.forEach(function(input) {
            ensureInputVisibility(input);
            
            // Event listener'ları ekle (sadece bir kez)
            if (!input.dataset.fixed) {
                input.addEventListener('input', function() {
                    ensureInputVisibility(this);
                });
                
                input.addEventListener('focus', function() {
                    ensureInputVisibility(this);
                });
                
                input.addEventListener('blur', function() {
                    ensureInputVisibility(this);
                });
                
                input.dataset.fixed = 'true';
            }
        });
    }
    
    /**
     * Tüm form elementlerini düzelt
     */
    function fixAllFormElements() {
        fixAllSelects();
        fixAllInputs();
    }
    
    // Sayfa yüklendiğinde çalıştır
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', function() {
            setTimeout(fixAllFormElements, 100);
            setTimeout(fixAllFormElements, 500);
        });
    } else {
        setTimeout(fixAllFormElements, 100);
        setTimeout(fixAllFormElements, 500);
    }
    
    // Dinamik olarak eklenen elementler için MutationObserver
    const observer = new MutationObserver(function(mutations) {
        let shouldFix = false;
        mutations.forEach(function(mutation) {
            if (mutation.addedNodes.length > 0) {
                mutation.addedNodes.forEach(function(node) {
                    if (node.nodeType === 1) { // Element node
                        if (node.tagName === 'SELECT' || 
                            node.tagName === 'INPUT' || 
                            node.tagName === 'TEXTAREA' ||
                            node.querySelector('select, input, textarea')) {
                            shouldFix = true;
                        }
                    }
                });
            }
        });
        
        if (shouldFix) {
            setTimeout(fixAllFormElements, 100);
        }
    });
    
    observer.observe(document.body, {
        childList: true,
        subtree: true
    });
    
    // Form submit edildiğinde de kontrol et
    document.addEventListener('submit', function(e) {
        setTimeout(fixAllFormElements, 100);
    });
    
    // Window focus olduğunda kontrol et
    window.addEventListener('focus', function() {
        setTimeout(fixAllFormElements, 100);
    });
    
})();

