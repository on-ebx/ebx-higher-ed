package com.on.ebx.highered;

import jakarta.servlet.annotation.WebListener;

import com.orchestranetworks.module.ModuleRegistrationListener;

/**
 * Registration of the ebx-higher-ed module. The module serves the Higher Ed People 360 home page
 * (www/people360) under /ebx-higher-ed. The EBX configuration itself (data model, dataspaces,
 * workflows, perspective, views, DAM and matching) is not created by code: it is imported from the staging
 * archive in staging/archives (see tools/staging_import.sh).
 */
@WebListener
public final class HigherEdModuleRegistration extends ModuleRegistrationListener
{
}
