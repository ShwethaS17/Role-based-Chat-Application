document.addEventListener("DOMContentLoaded", () => {
  const campusItems = document.querySelectorAll('.campus-col');

  campusItems.forEach(item => {
    item.addEventListener('click', function () {
      const existing = this.querySelector('.alt-watermark');

      if (existing) {
        existing.remove(); // Hide watermark
        return;
      }

      const img = this.querySelector('img');
      const altText = img.alt;

      const watermark = document.createElement('div');
      watermark.className = 'alt-watermark';
      watermark.innerText = altText;

      this.appendChild(watermark);
    });
  });
});
