
// Функция для обновления списка систем при выборе цеха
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
                
                systemSelect.value = ""; // Все
            })
            .catch(error => console.error('Ошибка при загрузке систем:', error));
	}

// Функция переключения видимости фильтров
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