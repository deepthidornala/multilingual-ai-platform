const { createProxyMiddleware } = require('http-proxy-middleware');

module.exports = function (app) {
  app.use(
    '/signmt-api',
    createProxyMiddleware({
      target: 'https://us-central1-sign-mt.cloudfunctions.net',
      changeOrigin: true,
      pathRewrite: { '^/signmt-api': '' },
    })
  );
};
