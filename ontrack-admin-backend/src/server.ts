import 'dotenv/config';
import app from './app';
import { connectDatabase } from './config/database';
import { env } from './config/env';

const startServer = async (): Promise<void> => {
  await connectDatabase();

  const server = app.listen(env.PORT, () => {
    console.log(`\n🚀 ON TRACK Admin API started`);
    console.log(`🌍 Environment : ${env.NODE_ENV}`);
    console.log(`🔗 Server URL  : http://localhost:${env.PORT}`);
    console.log(`📚 Swagger Docs: http://localhost:${env.PORT}/api-docs`);
    console.log(`🏥 Health Check: http://localhost:${env.PORT}/health\n`);
  });

  const gracefulShutdown = (signal: string) => {
    console.log(`\n${signal} received. Shutting down gracefully...`);
    server.close(() => {
      console.log('✅ HTTP server closed');
      process.exit(0);
    });
  };

  process.on('SIGTERM', () => gracefulShutdown('SIGTERM'));
  process.on('SIGINT', () => gracefulShutdown('SIGINT'));

  process.on('unhandledRejection', (reason) => {
    console.error('Unhandled Rejection:', reason);
    server.close(() => process.exit(1));
  });
};

startServer().catch((err) => {
  console.error('Failed to start server:', err);
  process.exit(1);
});
