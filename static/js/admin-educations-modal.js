// Admin panelinde eğitimleri görüntüleme modal'ı
(function() {
    'use strict';
    
    // Modal HTML'i oluştur
    function createModal() {
        const modal = document.createElement('div');
        modal.id = 'educations-modal';
        modal.style.cssText = 'display: none; position: fixed; z-index: 10000; left: 0; top: 0; width: 100%; height: 100%; background-color: rgba(0,0,0,0.7);';
        
        const modalContent = document.createElement('div');
        modalContent.style.cssText = 'background-color: #2d2d2d; margin: 5% auto; padding: 2rem; border: 1px solid #444444; border-radius: 12px; width: 90%; max-width: 600px; box-shadow: 0 4px 20px rgba(0,0,0,0.5);';
        
        const modalHeader = document.createElement('div');
        modalHeader.style.cssText = 'display: flex; justify-content: space-between; align-items: center; margin-bottom: 1.5rem; padding-bottom: 1rem; border-bottom: 1px solid #444444;';
        
        const modalTitle = document.createElement('h2');
        modalTitle.id = 'modal-title';
        modalTitle.style.cssText = 'color: #ffffff; margin: 0; font-size: 1.5rem; font-weight: 700;';
        modalTitle.textContent = 'Eğitimler';
        
        const closeBtn = document.createElement('span');
        closeBtn.innerHTML = '&times;';
        closeBtn.style.cssText = 'color: #ffffff; font-size: 2rem; font-weight: bold; cursor: pointer; line-height: 1;';
        closeBtn.onclick = function() {
            modal.style.display = 'none';
        };
        
        modalHeader.appendChild(modalTitle);
        modalHeader.appendChild(closeBtn);
        
        const modalBody = document.createElement('div');
        modalBody.id = 'modal-body';
        modalBody.style.cssText = 'color: #ffffff; max-height: 400px; overflow-y: auto;';
        
        modalContent.appendChild(modalHeader);
        modalContent.appendChild(modalBody);
        modal.appendChild(modalContent);
        
        // Modal dışına tıklanınca kapat
        modal.onclick = function(e) {
            if (e.target === modal) {
                modal.style.display = 'none';
            }
        };
        
        document.body.appendChild(modal);
        return modal;
    }
    
    // Modal'ı göster
    function showModal(courses) {
        let modal = document.getElementById('educations-modal');
        if (!modal) {
            modal = createModal();
        }
        
        const modalBody = document.getElementById('modal-body');
        const modalTitle = document.getElementById('modal-title');
        
        if (courses.length === 0) {
            modalTitle.textContent = 'Eğitimler (0)';
            modalBody.innerHTML = '<p style="color: #ffffff; text-align: center; padding: 2rem;">Henüz eğitim kaydı bulunmamaktadır.</p>';
        } else {
            modalTitle.textContent = `Eğitimler (${courses.length})`;
            let coursesHtml = '<ul style="list-style: none; padding: 0; margin: 0;">';
            courses.forEach(function(course, index) {
                coursesHtml += `
                    <li style="padding: 0.75rem 1rem; margin-bottom: 0.5rem; background: #1a1a1a; border-radius: 6px; border-left: 3px solid var(--ideametrik-orange);">
                        <span style="color: #ffffff; font-weight: 500;">${index + 1}. ${course}</span>
                    </li>
                `;
            });
            coursesHtml += '</ul>';
            modalBody.innerHTML = coursesHtml;
        }
        
        modal.style.display = 'block';
    }
    
    // Sayfa yüklendiğinde buton event listener'larını ekle
    function initButtons() {
        const buttons = document.querySelectorAll('.btn-educations');
        buttons.forEach(function(button) {
            button.addEventListener('click', function() {
                const coursesJson = this.getAttribute('data-courses');
                try {
                    const courses = JSON.parse(coursesJson);
                    showModal(courses);
                } catch (e) {
                    console.error('Error parsing courses:', e);
                    showModal([]);
                }
            });
        });
    }
    
    // Sayfa yüklendiğinde çalıştır
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', initButtons);
    } else {
        initButtons();
    }
    
    // Dinamik olarak eklenen butonlar için MutationObserver
    const observer = new MutationObserver(function(mutations) {
        initButtons();
    });
    
    observer.observe(document.body, {
        childList: true,
        subtree: true
    });
    
    // ESC tuşu ile modal'ı kapat
    document.addEventListener('keydown', function(e) {
        if (e.key === 'Escape') {
            const modal = document.getElementById('educations-modal');
            if (modal && modal.style.display === 'block') {
                modal.style.display = 'none';
            }
        }
    });
})();



















