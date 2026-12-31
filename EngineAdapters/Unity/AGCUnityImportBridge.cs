
using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.AssetImporters;
using UnityEngine;

namespace AGCCharacterPipeline.Editor
{
    [Serializable]
    public class AGCUnityImportRequest
    {
        public string[] assetPaths;
        public string animationType;
    }

    [Serializable]
    public class AGCUnityImportedAsset
    {
        public string assetPath;
        public string mainAssetName;
        public string mainAssetType;
        public string[] subAssetNames;
        public string[] subAssetTypes;
    }

    [Serializable]
    public class AGCUnityImportResponse
    {
        public bool success;
        public string unityVersion;
        public string error;
        public AGCUnityImportedAsset[] importedAssets;
    }

    public static class AGCUnityImportBridge
    {
        private const string RequestVariable =
            "AGC_UNITY_IMPORT_REQUEST";

        private const string ResponseVariable =
            "AGC_UNITY_IMPORT_RESPONSE";

        public static void Import()
        {
            string responsePath =
                Environment.GetEnvironmentVariable(ResponseVariable);

            AGCUnityImportResponse response =
                new AGCUnityImportResponse();

            response.success = false;
            response.unityVersion = Application.unityVersion;
            response.error = "";
            response.importedAssets =
                new AGCUnityImportedAsset[0];

            try
            {
                string requestPath =
                    Environment.GetEnvironmentVariable(RequestVariable);

                if (String.IsNullOrEmpty(requestPath) ||
                    String.IsNullOrEmpty(responsePath))
                {
                    throw new Exception(
                        "Unity import request/response paths are missing."
                    );
                }

                if (!File.Exists(requestPath))
                {
                    throw new Exception(
                        "Unity import request file does not exist."
                    );
                }

                string json = File.ReadAllText(requestPath);
                AGCUnityImportRequest request =
                    JsonUtility.FromJson<AGCUnityImportRequest>(json);

                if (request == null ||
                    request.assetPaths == null ||
                    request.assetPaths.Length == 0)
                {
                    throw new Exception(
                        "Unity import request contains no asset paths."
                    );
                }

                ModelImporterAnimationType animationType =
                    ParseAnimationType(request.animationType);

                List<AGCUnityImportedAsset> imported =
                    new List<AGCUnityImportedAsset>();

                foreach (string assetPath in request.assetPaths)
                {
                    ValidateAssetPath(assetPath);

                    AssetDatabase.ImportAsset(
                        assetPath,
                        ImportAssetOptions.ForceUpdate
                    );

                    ModelImporter importer =
                        AssetImporter.GetAtPath(assetPath)
                            as ModelImporter;

                    if (importer == null)
                    {
                        throw new Exception(
                            "No ModelImporter was created for: " +
                            assetPath
                        );
                    }

                    importer.animationType = animationType;
                    importer.SaveAndReimport();

                    UnityEngine.Object mainAsset =
                        AssetDatabase.LoadMainAssetAtPath(assetPath);

                    if (!(mainAsset is GameObject))
                    {
                        throw new Exception(
                            "FBX main asset is not a GameObject: " +
                            assetPath
                        );
                    }

                    UnityEngine.Object[] allAssets =
                        AssetDatabase.LoadAllAssetsAtPath(assetPath);

                    List<string> subNames = new List<string>();
                    List<string> subTypes = new List<string>();

                    foreach (UnityEngine.Object asset in allAssets)
                    {
                        if (asset == null || asset == mainAsset)
                        {
                            continue;
                        }

                        subNames.Add(asset.name);
                        subTypes.Add(asset.GetType().FullName);
                    }

                    AGCUnityImportedAsset item =
                        new AGCUnityImportedAsset();

                    item.assetPath = assetPath;
                    item.mainAssetName = mainAsset.name;
                    item.mainAssetType =
                        mainAsset.GetType().FullName;
                    item.subAssetNames = subNames.ToArray();
                    item.subAssetTypes = subTypes.ToArray();

                    imported.Add(item);
                }

                response.success = true;
                response.importedAssets = imported.ToArray();
            }
            catch (Exception exception)
            {
                response.success = false;
                response.error = exception.ToString();
            }

            try
            {
                if (!String.IsNullOrEmpty(responsePath))
                {
                    File.WriteAllText(
                        responsePath,
                        JsonUtility.ToJson(response, true)
                    );
                }
            }
            catch (Exception writeException)
            {
                Debug.LogException(writeException);
                EditorApplication.Exit(1);
                return;
            }

            if (response.success)
            {
                EditorApplication.Exit(0);
            }
            else
            {
                Debug.LogError(response.error);
                EditorApplication.Exit(1);
            }
        }

        private static void ValidateAssetPath(string assetPath)
        {
            if (String.IsNullOrEmpty(assetPath))
            {
                throw new Exception("An FBX asset path is empty.");
            }

            string normalized = assetPath.Replace('\\', '/');

            if (!normalized.StartsWith(
                    "Assets/",
                    StringComparison.OrdinalIgnoreCase))
            {
                throw new Exception(
                    "FBX path must be inside Assets: " + assetPath
                );
            }

            if (!normalized.EndsWith(
                    ".fbx",
                    StringComparison.OrdinalIgnoreCase))
            {
                throw new Exception(
                    "Only FBX files are supported: " + assetPath
                );
            }

            if (normalized.Contains("../") ||
                normalized.Contains("/.."))
            {
                throw new Exception(
                    "FBX path contains traversal: " + assetPath
                );
            }
        }

        private static ModelImporterAnimationType ParseAnimationType(
            string value)
        {
            string normalized =
                String.IsNullOrEmpty(value)
                    ? "Generic"
                    : value.Trim();

            if (String.Equals(
                    normalized, "Generic",
                    StringComparison.OrdinalIgnoreCase))
            {
                return ModelImporterAnimationType.Generic;
            }

            if (String.Equals(
                    normalized, "Humanoid",
                    StringComparison.OrdinalIgnoreCase))
            {
                return ModelImporterAnimationType.Human;
            }

            if (String.Equals(
                    normalized, "Legacy",
                    StringComparison.OrdinalIgnoreCase))
            {
                return ModelImporterAnimationType.Legacy;
            }

            if (String.Equals(
                    normalized, "None",
                    StringComparison.OrdinalIgnoreCase))
            {
                return ModelImporterAnimationType.None;
            }

            throw new Exception(
                "Unsupported animation type: " + normalized
            );
        }
    }
}
