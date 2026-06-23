module.exports = {
  pdf_options: {
    format: 'A4',
    margin: {
      top: '20mm',
      right: '15mm',
      bottom: '20mm',
      left: '15mm',
    },
    printBackground: true,
    displayHeaderFooter: true,
    headerTemplate: '<div></div>',
    footerTemplate:
      '<div style="width: 100%; text-align: center; font-size: 9px; color: #888; padding-bottom: 5mm; font-family: sans-serif;">' +
      '<span class="pageNumber"></span> / <span class="totalPages"></span>' +
      '</div>',
  },
};
