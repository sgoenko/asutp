// Обработчик для скачивания файлов инструкций
document.addEventListener('DOMContentLoaded', function() {
    // Обработчик для скачивания DOC файлов
    const downloadLinks = document.querySelectorAll('.file-download-link');
    
    downloadLinks.forEach(link => {
        link.addEventListener('click', function(e) {
            e.preventDefault();
            const recordId = this.getAttribute('data-id');
            
            // Отправляем fetch-запрос
            fetch(`/manual/download/${recordId}`)
                .then(response => {
                    if (response.ok) {
                        return response.blob();
                    }
                    throw new Error('Файл не найден');
                })
                .then(blob => {
                    // Создаем временную ссылку для скачивания
                    const url = window.URL.createObjectURL(blob);
                    const a = document.createElement('a');
                    a.style.display = 'none';
                    a.href = url;
                    
                    // Получаем имя файла из заголовков или используем id
                    const fileName = link.getAttribute('title').replace('Скачать ', '') || `file_${recordId}`;
                    a.download = fileName;
                    
                    document.body.appendChild(a);
                    a.click();
                    
                    // Очистка
                    window.URL.revokeObjectURL(url);
                    document.body.removeChild(a);
                })
                .catch(error => {
                    console.error('Ошибка скачивания:', error);
                    alert('Ошибка при скачивании файла: ' + error.message);
                });
        });
    });

    // Обработчик для скачивания PDF файлов
    const pdfDownloadLinks = document.querySelectorAll('.pdf-download-link');
    
    pdfDownloadLinks.forEach(link => {
        link.addEventListener('click', function(e) {
            e.preventDefault();
            const recordId = this.getAttribute('data-id');
            
            // Отправляем fetch-запрос для PDF
            fetch(`/manual/download_pdf/${recordId}`)
                .then(response => {
                    if (response.ok) {
                        return response.blob();
                    }
                    throw new Error('PDF файл не найден');
                })
                .then(blob => {
                    // Создаем временную ссылку для скачивания
                    const url = window.URL.createObjectURL(blob);
                    const a = document.createElement('a');
                    a.style.display = 'none';
                    a.href = url;
                    
                    // Получаем имя файла из заголовков или используем id
                    const fileName = link.getAttribute('title').replace('Скачать ', '') || `pdf_${recordId}`;
                    a.download = fileName;
                    
                    document.body.appendChild(a);
                    a.click();
                    
                    // Очистка
                    window.URL.revokeObjectURL(url);
                    document.body.removeChild(a);
                })
                .catch(error => {
                    console.error('Ошибка скачивания PDF:', error);
                    alert('Ошибка при скачивании PDF файла: ' + error.message);
                });
        });
    });
});