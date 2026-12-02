// Airline operations lakehouse infrastructure.
// Deploys ADLS Gen2 (landing + lakehouse containers), Key Vault and a
// Databricks workspace. Deploy at resource group scope:
//   az deployment group create -g <rg> -f infra/main.bicep -p infra/parameters/dev.parameters.json

@description('Environment name, e.g. dev or prod')
param environment string = 'dev'

@description('Azure region for all resources')
param location string = resourceGroup().location

@description('Base name; resources derive unique names from it')
param baseName string = 'airlineops'

var suffix = uniqueString(resourceGroup().id)
var storageName = toLower('${baseName}${environment}${take(suffix, 6)}')
var keyVaultName = toLower('${baseName}-${environment}-kv-${take(suffix, 4)}')
var databricksName = '${baseName}-${environment}-dbw'

resource storage 'Microsoft.Storage/storageAccounts@2023-05-01' = {
  name: storageName
  location: location
  kind: 'StorageV2'
  sku: { name: 'Standard_LRS' }
  properties: {
    isHnsEnabled: true
    minimumTlsVersion: 'TLS1_2'
    allowBlobPublicAccess: false
  }
}

resource blobServices 'Microsoft.Storage/storageAccounts/blobServices@2023-05-01' = {
  parent: storage
  name: 'default'
}

resource landingContainer 'Microsoft.Storage/storageAccounts/blobServices/containers@2023-05-01' = {
  parent: blobServices
  name: 'landing'
}

resource lakehouseContainer 'Microsoft.Storage/storageAccounts/blobServices/containers@2023-05-01' = {
  parent: blobServices
  name: 'lakehouse'
}

resource keyVault 'Microsoft.KeyVault/vaults@2023-07-01' = {
  name: keyVaultName
  location: location
  properties: {
    sku: { family: 'A', name: 'standard' }
    tenantId: subscription().tenantId
    enableRbacAuthorization: true
    enableSoftDelete: true
  }
}

resource databricks 'Microsoft.Databricks/workspaces@2024-05-01' = {
  name: databricksName
  location: location
  sku: { name: 'premium' }
  properties: {
    publicNetworkAccess: 'Enabled'
  }
}

output storageAccountName string = storage.name
output databricksWorkspaceUrl string = databricks.properties.workspaceUrl
output keyVaultName string = keyVault.name
