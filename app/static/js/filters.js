
// обновление списка систем при выборе цеха
function updateSystems() {
    const departmentId = document.getElementById('department').value;
    const systemSelect = document.getElementById('system');
    
    // Сохраняем текущее выбранное значение системы
    const currentSystem = systemSelect.value;
    
    // Очищаем список систем, кроме первого варианта "Все"
    systemSelect.innerHTML = '<option value="">Все</option>';
    
    const url = departmentId ? `/position/get_systems?department_id=${departmentId}` : `/position/get_systems`; 

    fetch(url)
        .then(response => response.json())
        .then(data => {
            data.forEach(system => {
                const option = document.createElement('option');
                option.value = system.id;
                option.textContent = system.title;
                systemSelect.appendChild(option);
            });
            
            // Если была выбрана система, которая есть в новом списке, сохраняем выбор
            if (currentSystem && data.some(system => system.id == currentSystem)) {
                systemSelect.value = currentSystem;
            } else {
                systemSelect.value = ""; // Все
            }
        })
        .catch(error => console.error('Ошибка при загрузке систем:', error));
}

// переключение видимости фильтров
function toggleFilters() {
    const filtersCard = document.getElementById('filtersCard');
    const hiddenInput = document.getElementById('filtersHiddenInput');
    const isHidden = filtersCard.style.display === 'none';
    
    filtersCard.style.display = isHidden ? 'block' : 'none';
    hiddenInput.value = isHidden ? '0' : '1';
    
    // Сохраняем состояние в localStorage
    localStorage.setItem('filtersHidden', !isHidden);
}

function confirmDelete(form, recordInfo) {
    if (confirm(`Удалить ${recordInfo}?`)) {
        form.submit();
    }
}

// фильтрация систем по имени в формах добавления/редактирования
let filterTimeout;

function filterSystems() {
    const filterInput = document.getElementById('systemFilter');
    const filterValue = filterInput.value;
    
    // Очищаем предыдущий таймаут
    clearTimeout(filterTimeout);
    
    // Устанавливаем новый таймаут на 500 мс
    filterTimeout = setTimeout(() => {
        // Фильтруем только после ввода 3 символов
        if (filterValue.length >= 3) {
            // Обновляем URL с параметром фильтра
            const currentUrl = new URL(window.location.href);
            currentUrl.searchParams.set('system_filter', filterValue);
            window.location.href = currentUrl.toString();
        } else if (filterValue.length === 0) {
            // Если поле очищено, удаляем параметр фильтра
            const currentUrl = new URL(window.location.href);
            currentUrl.searchParams.delete('system_filter');
            window.location.href = currentUrl.toString();
        }
    }, 500); // 500 мс = 0.5 секунды
}

// Очистка таймаута при разгрузке страницы
window.addEventListener('beforeunload', function() {
    clearTimeout(filterTimeout);
});