import * as THREE from 'three';
import atlasUrl from '../assets/textures/enemy-atlas.png?inline';

/**
 * 人類敵人共用的小貼圖集（docs/37 7.5；tools/blender/humans_jp.py 畫的）：畫出來的臉、胴丸、陣笠、盾…
 * 所有敵人圖層用同一張、同一個材質設定 → 同一個著色器程式（p1 的程式數不變）。
 * 左上角 (0, 0) 是純白：程式建的舊模型 UV 全設成 0，取樣到白色 = 只用頂點色，和以前一樣。
 */
let tex: THREE.Texture | null = null;
export function enemyAtlas(): THREE.Texture {
  if (tex) return tex;
  // data URL 用 Image 解碼（不用 fetch：Artifact 的沙盒可能擋 connect-src）；解碼完成前 three 綁的是空貼圖，開局前早就解完了
  const img = new Image();
  const t = new THREE.Texture(img);
  t.colorSpace = THREE.SRGBColorSpace;
  t.flipY = false; // glTF 的 UV 原點在左上
  t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping; // UV (0, 0) 不會繞到右下角去混色
  t.anisotropy = 4;
  img.onload = () => {
    t.needsUpdate = true;
  };
  img.src = atlasUrl;
  tex = t;
  return t;
}

/** 程式建的敵人幾何：UV 全部設成 0（指到貼圖集左上角的純白）。原本的 UV 是各個基本形狀自己的，會取樣到臉或盔甲 */
export function whiteUv(g: THREE.BufferGeometry): THREE.BufferGeometry {
  g.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(g.getAttribute('position').count * 2), 2));
  return g;
}
