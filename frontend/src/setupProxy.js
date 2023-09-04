const { createProxyMiddleware } = require('http-proxy-middleware');

module.exports = function(app) {
	  app.use(
		      '/api',
		      createProxyMiddleware({
			            target: 'http://bankereaze.chat', // Replace with your API's domain or IP
			            changeOrigin: true,
			          })
		    );
};
