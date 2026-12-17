from web.dependencies.persistence_dependencies import (
    get_user_repository,
    get_team_repository,
    get_team_member_repository,
    get_refresh_token_repository,
    get_bracket_repository,
    get_bracket_group_repository,
    get_bracket_group_team_repository,
    get_match_repository,
    get_match_event_repository,
    get_match_set_repository,
    get_season_repository,
    get_audit_log_repository,
    get_modality_repository,
    get_modality_configuration_repository,
    get_volleyball_modality_configuration_repository,
    get_device_token_repository,
)

from web.dependencies.commons_dependencies import (
    get_audit_logger,
    get_broadcaster,
)

from web.dependencies.security_dependencies import (
    get_jwt_provider,
    get_current_user_id,
    get_current_user,
    get_optional_current_user,
    require_authenticated_user,
    require_role,
    require_monitor,
    require_admin,
    get_live_ticket_port,
)

from web.dependencies.business.user_dependencies import (
    create_user_port,
    get_user_profile_port,
    get_create_user_by_admin_port,
    get_update_user_by_admin_port,
    get_list_users_port,
    get_get_user_by_admin_port,
)

from web.dependencies.business.team_dependencies import (
    get_create_team_port,
    get_approve_team_port,
    get_confirm_donation_team_port,
    get_team_details_port,
    get_team_invite_info_port,
    get_join_team_via_invite_port,
    get_list_teams_port,
    get_select_captain_port,
    get_remove_member_port,
    get_leave_team_port,
    get_submit_team_port,
)

from web.dependencies.business.modality_dependencies import (
    get_create_modality_port,
)

from web.dependencies.business.storage_dependencies import (
    get_file_storage,
)

from web.dependencies.business.season_dependencies import (
    get_active_season_port,
    get_create_season_port,
    get_manage_season_port,
    get_close_registration_port,
    get_list_seasons_port,
    get_reopen_registration_port,
    get_season_details_port,
)

from web.dependencies.business.bracket_dependencies import (
    get_bracket_config_suggestion_port,
    get_bracket_details_port,
    get_list_bracket_matches_port,
    get_list_brackets_by_season_port,
    get_create_bracket_port,
    get_resort_bracket_port,
    get_draw_knockout_stage_port,
    get_update_match_port,
    get_delete_match_port,
)

from web.dependencies.business.match_dependencies import (
    get_start_match_port,
    get_register_goal_port,
    get_register_card_port,
    get_pause_clock_port,
    get_resume_clock_port,
    get_end_period_port,
    get_start_period_port,
    get_end_set_port,
    get_finish_match_port,
    get_start_penalty_shootout_port,
    get_register_penalty_kick_port,
    get_end_penalty_shootout_port,
    get_undo_last_event_port,
    get_delete_event_port,
    get_match_event_publisher,
)

from web.dependencies.business.auth_dependencies import (
    get_oauth_provider,
    get_login_with_suap_port,
    get_refresh_access_token_port,
    get_logout_port,
)

from web.dependencies.business.messaging_dependencies import (
    get_push_sender,
    get_register_device_token_port,
    get_remove_device_token_port,
    get_personal_notifier,
)

from web.dependencies.mapper_dependencies import (
    get_user_model_mapper,
    get_modality_model_mapper,
    get_team_model_mapper,
    get_season_model_mapper,
    get_bracket_model_mapper,
    get_match_model_mapper,
)

__all__ = [
    # Persistence Dependencies
    "get_user_repository",
    "get_team_repository",
    "get_team_member_repository",
    "get_refresh_token_repository",
    "get_bracket_repository",
    "get_bracket_group_repository",
    "get_bracket_group_team_repository",
    "get_match_repository",
    "get_match_event_repository",
    "get_match_set_repository",
    "get_modality_repository",
    "get_modality_configuration_repository",
    "get_volleyball_modality_configuration_repository",
    "get_season_repository",
    "get_audit_log_repository",
    "get_broadcaster",
    "get_device_token_repository",

    # Commons Dependencies
    "get_audit_logger",

    # Security Dependencies
    "get_jwt_provider",
    "get_current_user_id",
    "get_current_user",
    "get_optional_current_user",
    "require_authenticated_user",
    "require_role",
    "require_monitor",
    "require_admin",
    "get_live_ticket_port",

    # Business Dependencies - Users
    "create_user_port",
    "get_user_profile_port",
    "get_create_user_by_admin_port",
    "get_update_user_by_admin_port",
    "get_list_users_port",
    "get_get_user_by_admin_port",

    # Business Dependencies - Teams
    "get_create_team_port",
    "get_approve_team_port",
    "get_confirm_donation_team_port",
    "get_team_details_port",
    "get_team_invite_info_port",
    "get_join_team_via_invite_port",
    "get_list_teams_port",
    "get_select_captain_port",
    "get_remove_member_port",
    "get_leave_team_port",
    "get_submit_team_port",

    # Business Dependencies - Modalities
    "get_create_modality_port",

    # Business Dependencies - Storage
    "get_file_storage",

    # Business Dependencies - Seasons
    "get_active_season_port",
    "get_create_season_port",
    "get_manage_season_port",
    "get_close_registration_port",
    "get_list_seasons_port",
    "get_reopen_registration_port",
    "get_season_details_port",

    # Business Dependencies - Brackets
    "get_bracket_config_suggestion_port",
    "get_bracket_details_port",
    "get_list_bracket_matches_port",
    "get_list_brackets_by_season_port",
    "get_create_bracket_port",
    "get_resort_bracket_port",
    "get_draw_knockout_stage_port",
    "get_update_match_port",
    "get_delete_match_port",

    # Business Dependencies - Matches
    "get_start_match_port",
    "get_register_goal_port",
    "get_register_card_port",
    "get_pause_clock_port",
    "get_resume_clock_port",
    "get_end_period_port",
    "get_start_period_port",
    "get_end_set_port",
    "get_finish_match_port",
    "get_start_penalty_shootout_port",
    "get_register_penalty_kick_port",
    "get_end_penalty_shootout_port",
    "get_undo_last_event_port",
    "get_delete_event_port",
    "get_match_event_publisher",

    # Business Dependencies - Auth
    "get_oauth_provider",
    "get_login_with_suap_port",
    "get_refresh_access_token_port",
    "get_logout_port",

    # Business Dependencies - Messaging
    "get_register_device_token_port",
    "get_remove_device_token_port",
    "get_personal_notifier",
    "get_push_sender",

    # Mapper Dependencies
    "get_user_model_mapper",
    "get_modality_model_mapper",
    "get_team_model_mapper",
    "get_season_model_mapper",
    "get_bracket_model_mapper",
    "get_match_model_mapper",
]