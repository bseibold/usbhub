#!/bin/sh
# Puts the GitHub Pages site together: the 3D viewer and the parts of three.js
# it loads (served from the site, no CDN), with three.js' licence.
# usage: tools/build_site.sh <site> <three>   (three: the unpacked npm package)
set -eu
site=$1 three=$2
web=$(dirname "$0")/../hub-ch634x/enclosure/web
mkdir -p "$site/three/addons"
cp "$web"/*.html "$web"/*.js "$web"/*.json "$web"/*.glb "$site/"
cp "$three/build/three.module.js" "$three/build/three.core.js" "$three/LICENSE" "$site/three/"
for f in controls/OrbitControls.js loaders/GLTFLoader.js loaders/DRACOLoader.js \
         environments/RoomEnvironment.js utils/BufferGeometryUtils.js utils/SkeletonUtils.js \
         libs/draco/gltf/draco_decoder.js libs/draco/gltf/draco_decoder.wasm \
         libs/draco/gltf/draco_wasm_wrapper.js; do
  mkdir -p "$site/three/addons/$(dirname "$f")"
  cp "$three/examples/jsm/$f" "$site/three/addons/$f"
done
