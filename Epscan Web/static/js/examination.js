(() => {
  const form = document.querySelector('[data-exam-form]');
  if (!form) return;

  const modalityCards = [...form.querySelectorAll('[data-modality-card]')];
  const panels = [...form.querySelectorAll('[data-upload-panel]')];

  const activateModality = (modality) => {
    modalityCards.forEach((card) => {
      const selected = card.dataset.modalityCard === modality;
      card.classList.toggle('is-selected', selected);
      const input = card.querySelector('input[type="radio"]');
      if (input) input.checked = selected;
    });

    panels.forEach((panel) => {
      panel.hidden = panel.dataset.uploadPanel !== modality;
    });
  };

  modalityCards.forEach((card) => {
    const input = card.querySelector('input[type="radio"]');
    input?.addEventListener('change', () => activateModality(input.value));
  });

  form.querySelectorAll('[data-file-input]').forEach((input) => {
    const modality = input.name;
    const zone = form.querySelector(`[data-upload-zone="${modality}"]`);
    const summary = form.querySelector(`[data-file-summary="${modality}"]`);
    const nameNode = summary?.querySelector('[data-file-name]');
    const sizeNode = summary?.querySelector('[data-file-size]');
    const analyzeButton = summary?.querySelector('.analyze-btn');
    const mriPreview = summary?.querySelector('[data-mri-preview]');

    if (analyzeButton) analyzeButton.disabled = !input.files?.length;

    const update = () => {
      const file = input.files?.[0];
      if (!file) {
        if (nameNode) nameNode.textContent = 'Belum ada file';
        if (sizeNode) sizeNode.textContent = 'Pilih data untuk memulai.';
        if (analyzeButton) analyzeButton.disabled = true;
        return;
      }

      if (nameNode) nameNode.textContent = file.name;
      if (sizeNode) sizeNode.textContent = formatBytes(file.size);
      if (analyzeButton) analyzeButton.disabled = false;

      if (modality === 'mri' && mriPreview) {
        const reader = new FileReader();
        reader.addEventListener('load', () => {
          mriPreview.src = String(reader.result);
          mriPreview.hidden = false;
        });
        reader.readAsDataURL(file);
      }
    };

    input.addEventListener('change', update);

    if (zone) {
      ['dragenter', 'dragover'].forEach((eventName) => {
        zone.addEventListener(eventName, (event) => {
          event.preventDefault();
          zone.classList.add('is-dragover');
        });
      });
      ['dragleave', 'drop'].forEach((eventName) => {
        zone.addEventListener(eventName, (event) => {
          event.preventDefault();
          zone.classList.remove('is-dragover');
        });
      });
      zone.addEventListener('drop', (event) => {
        const files = event.dataTransfer?.files;
        if (!files?.length) return;
        const transfer = new DataTransfer();
        transfer.items.add(files[0]);
        input.files = transfer.files;
        input.dispatchEvent(new Event('change', { bubbles: true }));
      });
    }
  });

  function formatBytes(bytes) {
    if (bytes < 1024) return `${bytes} B`;
    const kb = bytes / 1024;
    if (kb < 1024) return `${kb.toFixed(1)} KB`;
    return `${(kb / 1024).toFixed(2)} MB`;
  }
})();
