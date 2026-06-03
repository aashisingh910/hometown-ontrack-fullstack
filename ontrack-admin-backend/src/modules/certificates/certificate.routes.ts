import { Router } from 'express';
import { getCertificates, getCertificate, generateCertificate } from './certificate.controller';

const router = Router();
router.get('/', getCertificates);
router.get('/:id', getCertificate);
router.post('/generate', generateCertificate);
export default router;
