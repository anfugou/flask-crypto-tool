import binascii
import base64
import hashlib
from gmssl import sm4
from gmssl.sm2 import CryptSM2
from gmssl import sm3 as gmssl_sm3
import json
from Crypto.Cipher import AES as PyCryptoAES, DES as PyCryptoDES, DES3 as PyCryptoDES3, ARC4 as PyCryptoARC4, Blowfish as PyCryptoBlowfish
from Crypto.Util.Padding import pad, unpad
from Crypto.PublicKey import RSA
from Crypto.Cipher import PKCS1_v1_5, PKCS1_OAEP


class CryptoService:
    """加密解密服务 - 支持 SM2/SM3/SM4/AES/DES/3DES/RSA/Base64/Hash 等"""

    SM4_IV = '00000000000000000000000000000000'  # 默认 IV

    # ==================== SM4 ====================

    @staticmethod
    def sm4_encrypt(plaintext: str, key_hex: str, mode='ECB', iv=None) -> str:
        """SM4 加密 (支持 ECB/CBC/CTR/OFB/CFB)"""
        key_bytes = bytes.fromhex(key_hex)

        if mode == 'CBC':
            iv_bytes = bytes.fromhex(iv) if iv else bytes.fromhex(CryptoService.SM4_IV)
            crypt = sm4.CryptSM4()
            crypt.set_key(key_bytes, sm4.SM4_ENCRYPT)
            encrypted = crypt.crypt_cbc(iv_bytes, plaintext.encode('utf-8'))
        elif mode == 'CTR':
            iv_bytes = bytes.fromhex(iv) if iv else bytes.fromhex(CryptoService.SM4_IV)
            crypt = sm4.CryptSM4()
            crypt.set_key(key_bytes, sm4.SM4_ENCRYPT)
            encrypted = crypt.crypt_ctr(iv_bytes, plaintext.encode('utf-8'))
        else:
            # ECB (default)
            crypt = sm4.CryptSM4()
            crypt.set_key(key_bytes, sm4.SM4_ENCRYPT)
            encrypted = crypt.crypt_ecb(plaintext.encode('utf-8'))

        return binascii.hexlify(encrypted).decode('utf-8').upper()

    @staticmethod
    def sm4_decrypt(ciphertext_hex: str, key_hex: str, mode='ECB', iv=None) -> str:
        """SM4 解密 (支持 ECB/CBC/CTR/OFB/CFB)"""
        try:
            key_bytes = bytes.fromhex(key_hex)
        except ValueError as e:
            raise ValueError(f"密钥格式错误，必须是有效的 Hex 字符串：{str(e)}")

        try:
            ciphertext_bytes = bytes.fromhex(ciphertext_hex)
        except ValueError as e:
            raise ValueError(f"密文格式错误，必须是有效的 Hex 字符串：{str(e)}")

        try:
            if mode == 'CBC':
                iv_bytes = bytes.fromhex(iv) if iv else bytes.fromhex(CryptoService.SM4_IV)
                crypt = sm4.CryptSM4()
                crypt.set_key(key_bytes, sm4.SM4_DECRYPT)
                decrypted = crypt.crypt_cbc(iv_bytes, ciphertext_bytes)
            elif mode == 'CTR':
                iv_bytes = bytes.fromhex(iv) if iv else bytes.fromhex(CryptoService.SM4_IV)
                crypt = sm4.CryptSM4()
                crypt.set_key(key_bytes, sm4.SM4_DECRYPT)
                decrypted = crypt.crypt_ctr(iv_bytes, ciphertext_bytes)
            else:
                # ECB (default)
                crypt = sm4.CryptSM4()
                crypt.set_key(key_bytes, sm4.SM4_DECRYPT)
                decrypted = crypt.crypt_ecb(ciphertext_bytes)

            try:
                return decrypted.decode('utf-8')
            except UnicodeDecodeError as e:
                raise ValueError(f"解密失败：解密后的数据不是有效的 UTF-8 字符串。可能是密钥错误、密文格式错误、或加密模式不匹配。原始错误：{str(e)}")
        except Exception as e:
            if "密钥格式错误" in str(e) or "密文格式错误" in str(e) or "解密失败" in str(e):
                raise
            raise ValueError(f"解密过程出错：{str(e)}")

    # ==================== SM2 ====================

    @staticmethod
    def sm2_encrypt(plaintext: str, public_key: str) -> str:
        """SM2 加密 (C1C3C2 模式)"""
        pk = public_key
        if pk.startswith('04'):
            pk = pk[2:]
        crypt = CryptSM2(public_key=pk, private_key='', mode=1)
        encrypted = crypt.encrypt(plaintext.encode('utf-8'))
        return binascii.hexlify(encrypted).decode('utf-8').upper()

    @staticmethod
    def sm2_decrypt(ciphertext_hex: str, private_key: str) -> str:
        """SM2 解密 (C1C3C2 模式)"""
        crypt = CryptSM2(public_key='', private_key=private_key, mode=1)
        decrypted = crypt.decrypt(bytes.fromhex(ciphertext_hex))
        return decrypted.decode('utf-8')

    # ==================== SM3 ====================

    @staticmethod
    def sm3_hash(data: str, salt: str = '') -> str:
        """SM3 哈希"""
        if salt:
            data = salt + data
        hash_hex = gmssl_sm3.sm3_hash(gmssl_sm3.bytes_to_list(data.encode('utf-8')))
        return hash_hex.upper()

    # ==================== AES ====================

    @staticmethod
    def aes_encrypt(plaintext: str, key: str, mode='ECB', iv=None) -> str:
        """AES 加密 (支持 ECB/CBC/CTR/OFB/CFB/GCM)"""
        key_bytes = CryptoService._normalize_key(key, [16, 24, 32])
        data = plaintext.encode('utf-8')

        if mode == 'CBC':
            iv_bytes = CryptoService._normalize_iv(iv, 16)
            cipher = PyCryptoAES.new(key_bytes, PyCryptoAES.MODE_CBC, iv=iv_bytes)
            encrypted = cipher.encrypt(pad(data, PyCryptoAES.block_size))
        elif mode == 'CTR':
            nonce = CryptoService._normalize_iv(iv, 8)
            cipher = PyCryptoAES.new(key_bytes, PyCryptoAES.MODE_CTR, nonce=nonce)
            encrypted = cipher.encrypt(data)
        elif mode == 'OFB':
            iv_bytes = CryptoService._normalize_iv(iv, 16)
            cipher = PyCryptoAES.new(key_bytes, PyCryptoAES.MODE_OFB, iv=iv_bytes)
            encrypted = cipher.encrypt(data)
        elif mode == 'CFB':
            iv_bytes = CryptoService._normalize_iv(iv, 16)
            cipher = PyCryptoAES.new(key_bytes, PyCryptoAES.MODE_CFB, iv=iv_bytes, segment_size=128)
            encrypted = cipher.encrypt(data)
        elif mode == 'GCM':
            nonce = CryptoService._normalize_iv(iv, 12)
            cipher = PyCryptoAES.new(key_bytes, PyCryptoAES.MODE_GCM, nonce=nonce)
            encrypted, tag = cipher.encrypt_and_digest(data)
            encrypted = encrypted + tag
        else:
            # ECB
            cipher = PyCryptoAES.new(key_bytes, PyCryptoAES.MODE_ECB)
            encrypted = cipher.encrypt(pad(data, PyCryptoAES.block_size))

        return binascii.hexlify(encrypted).decode('utf-8').upper()

    @staticmethod
    def aes_decrypt(ciphertext_hex: str, key: str, mode='ECB', iv=None) -> str:
        """AES 解密 (支持 ECB/CBC/CTR/OFB/CFB/GCM)"""
        key_bytes = CryptoService._normalize_key(key, [16, 24, 32])
        data = bytes.fromhex(ciphertext_hex)

        if mode == 'CBC':
            iv_bytes = CryptoService._normalize_iv(iv, 16)
            cipher = PyCryptoAES.new(key_bytes, PyCryptoAES.MODE_CBC, iv=iv_bytes)
            decrypted = unpad(cipher.decrypt(data), PyCryptoAES.block_size)
        elif mode == 'CTR':
            nonce = CryptoService._normalize_iv(iv, 8)
            cipher = PyCryptoAES.new(key_bytes, PyCryptoAES.MODE_CTR, nonce=nonce)
            decrypted = cipher.decrypt(data)
        elif mode == 'OFB':
            iv_bytes = CryptoService._normalize_iv(iv, 16)
            cipher = PyCryptoAES.new(key_bytes, PyCryptoAES.MODE_OFB, iv=iv_bytes)
            decrypted = cipher.decrypt(data)
        elif mode == 'CFB':
            iv_bytes = CryptoService._normalize_iv(iv, 16)
            cipher = PyCryptoAES.new(key_bytes, PyCryptoAES.MODE_CFB, iv=iv_bytes, segment_size=128)
            decrypted = cipher.decrypt(data)
        elif mode == 'GCM':
            nonce = CryptoService._normalize_iv(iv, 12)
            encrypted_data = data[:-16]
            tag = data[-16:]
            cipher = PyCryptoAES.new(key_bytes, PyCryptoAES.MODE_GCM, nonce=nonce)
            decrypted = cipher.decrypt_and_verify(encrypted_data, tag)
        else:
            # ECB
            cipher = PyCryptoAES.new(key_bytes, PyCryptoAES.MODE_ECB)
            decrypted = unpad(cipher.decrypt(data), PyCryptoAES.block_size)

        return decrypted.decode('utf-8')

    # ==================== DES ====================

    @staticmethod
    def des_encrypt(plaintext: str, key: str, mode='ECB', iv=None) -> str:
        """DES 加密 (支持 ECB/CBC)"""
        key_bytes = CryptoService._normalize_key(key, [8])
        data = plaintext.encode('utf-8')

        if mode == 'CBC':
            iv_bytes = CryptoService._normalize_iv(iv, 8)
            cipher = PyCryptoDES.new(key_bytes, PyCryptoDES.MODE_CBC, iv=iv_bytes)
            encrypted = cipher.encrypt(pad(data, PyCryptoDES.block_size))
        else:
            cipher = PyCryptoDES.new(key_bytes, PyCryptoDES.MODE_ECB)
            encrypted = cipher.encrypt(pad(data, PyCryptoDES.block_size))

        return binascii.hexlify(encrypted).decode('utf-8').upper()

    @staticmethod
    def des_decrypt(ciphertext_hex: str, key: str, mode='ECB', iv=None) -> str:
        """DES 解密 (支持 ECB/CBC)"""
        key_bytes = CryptoService._normalize_key(key, [8])
        data = bytes.fromhex(ciphertext_hex)

        if mode == 'CBC':
            iv_bytes = CryptoService._normalize_iv(iv, 8)
            cipher = PyCryptoDES.new(key_bytes, PyCryptoDES.MODE_CBC, iv=iv_bytes)
            decrypted = unpad(cipher.decrypt(data), PyCryptoDES.block_size)
        else:
            cipher = PyCryptoDES.new(key_bytes, PyCryptoDES.MODE_ECB)
            decrypted = unpad(cipher.decrypt(data), PyCryptoDES.block_size)

        return decrypted.decode('utf-8')

    # ==================== 3DES (Triple DES) ====================

    @staticmethod
    def des3_encrypt(plaintext: str, key: str, mode='ECB', iv=None) -> str:
        """3DES 加密 (支持 ECB/CBC)"""
        key_bytes = CryptoService._normalize_key(key, [16, 24])
        data = plaintext.encode('utf-8')

        if mode == 'CBC':
            iv_bytes = CryptoService._normalize_iv(iv, 8)
            cipher = PyCryptoDES3.new(key_bytes, PyCryptoDES3.MODE_CBC, iv=iv_bytes)
            encrypted = cipher.encrypt(pad(data, PyCryptoDES3.block_size))
        else:
            cipher = PyCryptoDES3.new(key_bytes, PyCryptoDES3.MODE_ECB)
            encrypted = cipher.encrypt(pad(data, PyCryptoDES3.block_size))

        return binascii.hexlify(encrypted).decode('utf-8').upper()

    @staticmethod
    def des3_decrypt(ciphertext_hex: str, key: str, mode='ECB', iv=None) -> str:
        """3DES 解密 (支持 ECB/CBC)"""
        key_bytes = CryptoService._normalize_key(key, [16, 24])
        data = bytes.fromhex(ciphertext_hex)

        if mode == 'CBC':
            iv_bytes = CryptoService._normalize_iv(iv, 8)
            cipher = PyCryptoDES3.new(key_bytes, PyCryptoDES3.MODE_CBC, iv=iv_bytes)
            decrypted = unpad(cipher.decrypt(data), PyCryptoDES3.block_size)
        else:
            cipher = PyCryptoDES3.new(key_bytes, PyCryptoDES3.MODE_ECB)
            decrypted = unpad(cipher.decrypt(data), PyCryptoDES3.block_size)

        return decrypted.decode('utf-8')

    # ==================== RC4 ====================

    @staticmethod
    def rc4_encrypt(plaintext: str, key: str) -> str:
        """RC4 加密"""
        key_bytes = key.encode('utf-8') if not all(c in '0123456789abcdefABCDEF' for c in key) else bytes.fromhex(key)
        cipher = PyCryptoARC4.new(key_bytes)
        encrypted = cipher.encrypt(plaintext.encode('utf-8'))
        return binascii.hexlify(encrypted).decode('utf-8').upper()

    @staticmethod
    def rc4_decrypt(ciphertext_hex: str, key: str) -> str:
        """RC4 解密"""
        key_bytes = key.encode('utf-8') if not all(c in '0123456789abcdefABCDEF' for c in key) else bytes.fromhex(key)
        cipher = PyCryptoARC4.new(key_bytes)
        decrypted = cipher.decrypt(bytes.fromhex(ciphertext_hex))
        return decrypted.decode('utf-8')

    # ==================== Blowfish ====================

    @staticmethod
    def blowfish_encrypt(plaintext: str, key: str, mode='ECB', iv=None) -> str:
        """Blowfish 加密 (支持 ECB/CBC)"""
        key_bytes = key.encode('utf-8')[:56]  # Blowfish key up to 448 bits
        data = plaintext.encode('utf-8')

        if mode == 'CBC':
            iv_bytes = CryptoService._normalize_iv(iv, 8)
            cipher = PyCryptoBlowfish.new(key_bytes, PyCryptoBlowfish.MODE_CBC, iv=iv_bytes)
            encrypted = cipher.encrypt(pad(data, PyCryptoBlowfish.block_size))
        else:
            cipher = PyCryptoBlowfish.new(key_bytes, PyCryptoBlowfish.MODE_ECB)
            encrypted = cipher.encrypt(pad(data, PyCryptoBlowfish.block_size))

        return binascii.hexlify(encrypted).decode('utf-8').upper()

    @staticmethod
    def blowfish_decrypt(ciphertext_hex: str, key: str, mode='ECB', iv=None) -> str:
        """Blowfish 解密 (支持 ECB/CBC)"""
        key_bytes = key.encode('utf-8')[:56]
        data = bytes.fromhex(ciphertext_hex)

        if mode == 'CBC':
            iv_bytes = CryptoService._normalize_iv(iv, 8)
            cipher = PyCryptoBlowfish.new(key_bytes, PyCryptoBlowfish.MODE_CBC, iv=iv_bytes)
            decrypted = unpad(cipher.decrypt(data), PyCryptoBlowfish.block_size)
        else:
            cipher = PyCryptoBlowfish.new(key_bytes, PyCryptoBlowfish.MODE_ECB)
            decrypted = unpad(cipher.decrypt(data), PyCryptoBlowfish.block_size)

        return decrypted.decode('utf-8')

    # ==================== RSA ====================

    @staticmethod
    def rsa_encrypt(plaintext: str, public_key_pem: str) -> str:
        """RSA 加密 (PKCS1_OAEP)"""
        key = RSA.import_key(public_key_pem)
        cipher = PKCS1_OAEP.new(key)
        encrypted = cipher.encrypt(plaintext.encode('utf-8'))
        return binascii.hexlify(encrypted).decode('utf-8').upper()

    @staticmethod
    def rsa_decrypt(ciphertext_hex: str, private_key_pem: str) -> str:
        """RSA 解密 (PKCS1_OAEP)"""
        key = RSA.import_key(private_key_pem)
        cipher = PKCS1_OAEP.new(key)
        decrypted = cipher.decrypt(bytes.fromhex(ciphertext_hex))
        return decrypted.decode('utf-8')

    @staticmethod
    def rsa_sign(data: str, private_key_pem: str) -> str:
        """RSA 签名"""
        key = RSA.import_key(private_key_pem)
        h = hashlib.sha256(data.encode('utf-8'))
        cipher = PKCS1_v1_5.new(key)
        signature = cipher.sign(h)
        return binascii.hexlify(signature).decode('utf-8').upper()

    @staticmethod
    def rsa_verify(data: str, signature_hex: str, public_key_pem: str) -> bool:
        """RSA 验签"""
        try:
            key = RSA.import_key(public_key_pem)
            h = hashlib.sha256(data.encode('utf-8'))
            cipher = PKCS1_v1_5.new(key)
            return cipher.verify(h, bytes.fromhex(signature_hex))
        except:
            return False

    # ==================== Base64 ====================

    @staticmethod
    def base64_encode(plaintext: str) -> str:
        """Base64 编码"""
        return base64.b64encode(plaintext.encode('utf-8')).decode('utf-8')

    @staticmethod
    def base64_decode(encoded: str) -> str:
        """Base64 解码"""
        return base64.b64decode(encoded).decode('utf-8')

    # ==================== HEX ====================

    @staticmethod
    def hex_encode(plaintext: str) -> str:
        """HEX 编码 (字符串转十六进制)"""
        return binascii.hexlify(plaintext.encode('utf-8')).decode('utf-8').upper()

    @staticmethod
    def hex_decode(hex_str: str) -> str:
        """HEX 解码 (十六进制转字符串)"""
        return binascii.unhexlify(hex_str).decode('utf-8')

    # ==================== URL 编码 ====================

    @staticmethod
    def url_encode(plaintext: str) -> str:
        """URL 编码"""
        import urllib.parse
        return urllib.parse.quote(plaintext, safe='')

    @staticmethod
    def url_decode(encoded: str) -> str:
        """URL 解码"""
        import urllib.parse
        return urllib.parse.unquote(encoded)

    # ==================== Unicode 编码 ====================

    @staticmethod
    def unicode_encode(plaintext: str) -> str:
        """Unicode 编码 (中文转 \\uXXXX 形式)"""
        result = []
        for char in plaintext:
            if ord(char) > 127:
                result.append(f'\\u{ord(char):04x}')
            else:
                result.append(char)
        return ''.join(result)

    @staticmethod
    def unicode_decode(encoded: str) -> str:
        """Unicode 解码 (\\uXXXX 转中文)"""
        import re
        def replace_match(m):
            return chr(int(m.group(1), 16))
        return re.sub(r'\\u([0-9a-fA-F]{4})', replace_match, encoded)

    # ==================== Hash (MD5, SHA1, SHA256, SHA512) ====================

    @staticmethod
    def md5_hash(data: str, salt: str = '') -> str:
        """MD5 哈希"""
        if salt:
            data = salt + data
        return hashlib.md5(data.encode('utf-8')).hexdigest().upper()

    @staticmethod
    def sha1_hash(data: str, salt: str = '') -> str:
        """SHA1 哈希"""
        if salt:
            data = salt + data
        return hashlib.sha1(data.encode('utf-8')).hexdigest().upper()

    @staticmethod
    def sha256_hash(data: str, salt: str = '') -> str:
        """SHA256 哈希"""
        if salt:
            data = salt + data
        return hashlib.sha256(data.encode('utf-8')).hexdigest().upper()

    @staticmethod
    def sha512_hash(data: str, salt: str = '') -> str:
        """SHA512 哈希"""
        if salt:
            data = salt + data
        return hashlib.sha512(data.encode('utf-8')).hexdigest().upper()

    # ==================== 组合加密 ====================

    @staticmethod
    def build_full_request(plaintext: str, sm4_key: str, sm2_public_key: str, sm4_mode='ECB', iv=None) -> dict:
        """构造完整加密请求"""
        json.loads(plaintext)  # 验证 JSON 格式

        encrypted_body = CryptoService.sm4_encrypt(plaintext, sm4_key, sm4_mode, iv)
        encrypted_key = CryptoService.sm2_encrypt(sm4_key, sm2_public_key)

        return {
            'key': encrypted_key,
            'encryptBody': encrypted_body
        }

    # ==================== 辅助方法 ====================

    @staticmethod
    def _normalize_key(key: str, valid_lengths: list) -> bytes:
        """规范化密钥长度"""
        if all(c in '0123456789abcdefABCDEF' for c in key):
            key_bytes = bytes.fromhex(key)
        else:
            key_bytes = key.encode('utf-8')

        # Pad or truncate to valid length
        target_len = min(valid_lengths, key=lambda x: abs(x - len(key_bytes)))
        if len(key_bytes) < target_len:
            key_bytes = key_bytes.ljust(target_len, b'\0')
        elif len(key_bytes) > target_len:
            key_bytes = key_bytes[:target_len]
        return key_bytes

    @staticmethod
    def _normalize_iv(iv, length: int) -> bytes:
        """规范化 IV"""
        if iv:
            if isinstance(iv, str):
                if all(c in '0123456789abcdefABCDEF' for c in iv):
                    return bytes.fromhex(iv)[:length].ljust(length, b'\0')
                else:
                    return iv.encode('utf-8')[:length].ljust(length, b'\0')
            return iv[:length].ljust(length, b'\0')
        return b'\0' * length
