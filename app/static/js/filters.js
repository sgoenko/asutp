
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
                
                systemSelect.value = "";
            })
            .catch(error => console.error('Ошибка при загрузке систем:', error));
	}

